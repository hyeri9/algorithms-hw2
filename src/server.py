"""HTTP server for the in-memory URL shortener."""

from __future__ import annotations

import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, parse_qsl, quote, urlsplit

from src.shortener import Shortener

_MAX_FORM_LENGTH = 16_384


class ShortenerHTTPServer(ThreadingHTTPServer):
    """HTTP server that owns one shortener instance for its lifetime."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int]) -> None:
        self.shortener = Shortener()
        self.linear_shortener = Shortener(backend="linear")
        super().__init__(server_address, ShortenerRequestHandler)


class ShortenerRequestHandler(BaseHTTPRequestHandler):
    """Render the shortener and its actual separate-chaining table."""

    server: ShortenerHTTPServer

    def do_GET(self) -> None:
        parsed_target = urlsplit(self.path)
        path = parsed_target.path
        query = parse_qs(parsed_target.query)
        backend = query.get("backend", ["chaining"])[0]
        if backend not in ("chaining", "linear"):
            backend = "chaining"

        if path == "/":
            self._send_html(200, self._home_page(backend=backend))
            return
        if path == "/table":
            self._send_html(200, self._table_page(backend))
            return
        if path.startswith("/linear/") and path.count("/") == 2:
            code = path.removeprefix("/linear/")
            self._redirect_or_not_found(self.server.linear_shortener, code)
            return
        if path.startswith("/chaining/") and path.count("/") == 2:
            code = path.removeprefix("/chaining/")
            self._redirect_or_not_found(self.server.shortener, code)
            return
        if path.count("/") == 1 and path.startswith("/"):
            code = path[1:]
            self._redirect_or_not_found(self.server.shortener, code)
            return
        self._send_not_found()

    def _redirect_or_not_found(self, shortener: Shortener, code: str) -> None:
        try:
            url = shortener.expand(code)
        except (KeyError, ValueError):
            self._send_not_found()
            return
        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/shorten":
            self._send_not_found()
            return

        content_length_header = self.headers.get("Content-Length")
        try:
            content_length = int(content_length_header or "")
        except ValueError:
            self._send_bad_request("요청 본문 길이를 확인할 수 없습니다.")
            return
        if content_length < 0 or content_length > _MAX_FORM_LENGTH:
            self._send_bad_request("요청 본문이 너무 큽니다.")
            return

        raw_body = self.rfile.read(content_length)
        try:
            form_fields = parse_qsl(
                raw_body.decode("utf-8"),
                keep_blank_values=True,
                max_num_fields=10,
            )
        except (UnicodeDecodeError, ValueError):
            self._send_bad_request("폼 데이터를 읽을 수 없습니다.")
            return

        url = next((value for name, value in form_fields if name == "url"), None)
        if url is None:
            self._send_bad_request("URL을 입력해 주세요.")
            return
        backend = next(
            (value for name, value in form_fields if name == "backend"),
            "chaining",
        )
        if backend not in ("chaining", "linear"):
            self._send_bad_request("해시 방식을 선택해 주세요.")
            return
        shortener = (
            self.server.linear_shortener
            if backend == "linear"
            else self.server.shortener
        )
        try:
            code = shortener.shorten(url)
        except (TypeError, ValueError) as error:
            self._send_html(400, self._home_page(str(error), url, backend))
            return

        self._send_html(200, self._result_page(url, code, backend))

    def _send_html(self, status: int, document: str) -> None:
        body = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_not_found(self) -> None:
        self._send_html(
            404,
            self._page("찾을 수 없음", "<p>요청한 단축 링크를 찾을 수 없습니다.</p>"),
        )

    def _send_bad_request(self, message: str) -> None:
        self._send_html(400, self._home_page(message))

    @staticmethod
    def _page(title: str, content: str) -> str:
        safe_title = html.escape(title)
        return (
            "<!doctype html><html lang=\"ko\"><head>"
            '<meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width, initial-scale=1">'
            f"<title>{safe_title} - URL 단축기</title>"
            "<style>"
            "body{font-family:system-ui,sans-serif;line-height:1.55;"
            "max-width:960px;margin:0 auto;padding:24px;color:#172033;"
            "background:#f5f7fb}"
            "header,main{background:white;border:1px solid #dfe5ef;"
            "border-radius:12px;padding:20px;margin-bottom:16px}"
            "header{display:flex;justify-content:space-between;gap:16px;"
            "align-items:center}nav{display:flex;gap:16px}"
            "a{color:#1459a6}input[type=url]{box-sizing:border-box;width:100%;"
            "padding:12px;border:1px solid #aeb9ca;border-radius:6px}"
            "button{margin-top:12px;padding:10px 18px;border:0;border-radius:6px;"
            "background:#1459a6;color:white;font-size:1rem;cursor:pointer}"
            ".error{padding:10px;background:#fff0ee;color:#8e2115;"
            "border-radius:6px}.result,.stats{padding:14px;background:#f3f6fa;"
            "border-radius:8px;overflow-wrap:anywhere}"
            ".bucket{padding:14px;margin:12px 0;border:1px solid #dfe5ef;"
            "border-radius:8px;background:white}"
            ".bucket.collision{border:2px solid #d05a00;background:#fff7ed}"
            ".slot{padding:14px;margin:10px 0;border:1px solid #dfe5ef;"
            "border-radius:8px;background:white;overflow-wrap:anywhere}"
            ".slot.collision{border:2px solid #d05a00;background:#fff0dd}"
            ".slot.path{box-shadow:inset 5px 0 #4587d1}"
            ".slot.final{outline:2px solid #238636}"
            ".chain{display:flex;flex-direction:column;gap:10px;margin-top:12px}"
            ".node{padding:12px;background:#f5f7fb;border-radius:8px;"
            "overflow-wrap:anywhere}.arrow{font-weight:bold;color:#56647a}"
            ".null{color:#637083;font-family:monospace}"
            "table{width:100%;border-collapse:collapse;margin:10px 0}"
            "th,td{text-align:left;padding:7px;border:1px solid #dfe5ef}"
            "code{overflow-wrap:anywhere}details{margin-top:10px}"
            "@media(max-width:600px){body{padding:10px}header{align-items:flex-start;"
            "flex-direction:column}nav{flex-wrap:wrap}}"
            "</style></head><body>"
            '<header><a href="/"><strong>URL 단축기</strong></a>'
            '<nav><a href="/">홈</a><a href="/table">개별 체이닝 표</a>'
            '<a href="/table?backend=linear">'
            '선형 탐지 표</a></nav>'
            f"</header><main><h1>{safe_title}</h1>{content}</main>"
            "</body></html>"
        )

    def _home_page(
        self,
        error: str = "",
        value: str = "",
        backend: str = "chaining",
    ) -> str:
        message = ""
        if error:
            message = f'<p class="error">{html.escape(error)}</p>'
        safe_value = html.escape(value, quote=True)
        chaining_selected = " selected" if backend == "chaining" else ""
        linear_selected = " selected" if backend == "linear" else ""
        content = (
            "<p>긴 URL을 입력하면 짧은 링크를 만들 수 있습니다.</p>"
            f"{message}<form action=\"/shorten\" method=\"post\">"
            '<label for="url">원래 URL</label>'
            f'<input id="url" name="url" type="url" maxlength="2048" '
            f'required value="{safe_value}" placeholder="https://example.com">'
            '<label for="backend">해시 방식</label>'
            '<select id="backend" name="backend">'
            f'<option value="chaining"{chaining_selected}>개별 체이닝</option>'
            f'<option value="linear"{linear_selected}>선형 탐지</option>'
            "</select>"
            '<button type="submit">줄이기</button></form>'
        )
        return self._page("URL 줄이기", content)

    def _first_header_value(self, name: str) -> str:
        value = self.headers.get(name, "")
        return value.split(",", 1)[0].strip()

    @staticmethod
    def _validated_host(value: str) -> str | None:
        if not value or any(character.isspace() for character in value):
            return None
        if any(character in value for character in "/?#@\\"):
            return None
        try:
            parsed = urlsplit(f"//{value}")
            parsed.port
        except ValueError:
            return None
        if (
            parsed.hostname is None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            return None
        return value

    def _public_origin(self) -> str:
        host = self._validated_host(
            self._first_header_value("X-Forwarded-Host")
        )
        if host is None:
            host = self._validated_host(self._first_header_value("Host"))
        if host is None:
            server_host, server_port = self.server.server_address[:2]
            host = f"{server_host}:{server_port}"

        scheme = self._first_header_value("X-Forwarded-Proto").lower()
        if scheme not in ("http", "https"):
            scheme = "http"
        return f"{scheme}://{host}"

    def _short_url(self, code: str, backend: str = "chaining") -> str:
        escaped_code = quote(code, safe="")
        if backend == "linear":
            path = f"/linear/{escaped_code}"
        elif backend == "chaining":
            path = f"/{escaped_code}"
        else:
            path = f"/chaining/{escaped_code}"
        return f"{self._public_origin()}{path}"

    def _result_page(self, url: str, code: str, backend: str = "chaining") -> str:
        safe_url = html.escape(url)
        safe_code = html.escape(code)
        short_url = html.escape(self._short_url(code, backend), quote=True)
        content = (
            '<div class="result"><p><strong>원래 URL</strong><br>'
            f"<code>{safe_url}</code></p>"
            f"<p><strong>단축 코드</strong>: <code>{safe_code}</code></p>"
            f'<p><strong>단축 링크</strong>: <a href="{short_url}">'
            f"{short_url}</a></p></div>"
            f'<p><a href="/?backend={backend}">다른 URL 줄이기</a></p>'
            f'<p><a href="/table?backend={backend}">현재 방식의 테이블 보기</a></p>'
        )
        return self._page("단축 링크가 만들어졌습니다", content)

    def _table_page(self, backend: str = "chaining") -> str:
        if backend == "linear":
            shortener = self.server.linear_shortener
            return self._linear_table_page(shortener)

        shortener = self.server.shortener
        table = shortener.url_to_code_table
        content = (
            '<div class="stats">'
            "<p>방식: 개별 체이닝</p>"
            f"<p>테이블 크기: {table.capacity}</p>"
            f"<p>저장된 항목 수: {len(table)}</p>"
            f"<p>적재율: {table.load_factor:.4f}</p>"
            "</div>"
        )

        for bucket_index, head in enumerate(table.buckets):
            nodes = []
            node = head
            while node is not None:
                nodes.append(node)
                node = node.next

            bucket_class = "bucket collision" if len(nodes) > 1 else "bucket"
            content += (
                f'<section class="{bucket_class}">'
                f"<h2>버킷 {bucket_index}</h2>"
                f"<p>체인 길이: {len(nodes)}</p>"
            )
            if not nodes:
                content += '<p class="null">비어 있음</p></section>'
                continue

            content += '<div class="chain">'
            for position, table_node in enumerate(nodes):
                url = table_node.key
                code = table_node.value
                safe_url = html.escape(url)
                safe_code = html.escape(code)
                safe_link = html.escape(
                    self._short_url(code, shortener.backend),
                    quote=True,
                )
                first_bucket = table.hash_index(url)
                steps = table.hash_steps(url)
                content += (
                    '<article class="node">'
                    f"<p><strong>원래 URL:</strong> <code>{safe_url}</code></p>"
                    f"<p><strong>단축 코드:</strong> <code>{safe_code}</code></p>"
                    f'<p><strong>단축 링크:</strong> <a href="{safe_link}">'
                    f"{safe_link}</a></p>"
                    f"<p>최초 버킷 번호: {first_bucket}</p>"
                    '<details><summary>호너 해시 계산 보기</summary>'
                    "<table><thead><tr><th>문자</th><th>문자 코드</th>"
                    "<th>이전 해시값</th><th>계산식</th><th>계산 결과</th>"
                    "</tr></thead><tbody>"
                )
                for step in steps:
                    safe_character = html.escape(step.character)
                    content += (
                        "<tr>"
                        f"<td><code>{safe_character}</code></td>"
                        f"<td>{step.codepoint}</td>"
                        f"<td>{step.previous_hash}</td>"
                        f"<td>(31 × {step.previous_hash} + {step.codepoint}) "
                        f"% {step.capacity}</td>"
                        f"<td>계산 결과: {step.result}</td>"
                        "</tr>"
                    )
                content += "</tbody></table></details></article>"
                if position < len(nodes) - 1:
                    content += '<span class="arrow">→</span>'
            content += '<span class="arrow">→</span><strong class="null">NULL</strong>'
            content += "</div></section>"

        return self._page("URL → 코드 해시 테이블", content)

    def _linear_table_page(self, shortener: Shortener) -> str:
        table = shortener.url_to_code_table
        content = (
            '<div class="stats">'
            "<p>방식: 선형 탐지</p>"
            f"<p>테이블 크기: {table.capacity}</p>"
            f"<p>저장된 항목 수: {len(table)}</p>"
            f"<p>적재율: {table.load_factor:.4f}</p>"
            f"<p>배치 세대: {table.layout_version}</p>"
            "<p>아래 경로는 현재 용량에서의 실제 삽입/재해싱 기록입니다. "
            "테이블 크기가 늘면 기록도 새 배치 기준으로 다시 생성됩니다.</p>"
            "</div>"
        )
        collision_slots = table.collision_slots
        probe_path_slots = table.probe_path_slots
        slot_records = table.slot_records

        for index, entry in enumerate(table.slots):
            record = slot_records[index]
            is_collision = collision_slots[index]
            is_path = probe_path_slots[index]
            is_final = False
            if entry is not None and record is not None:
                is_final = index == record.final_index

            classes = ["slot"]
            if is_collision:
                classes.append("collision")
            if is_path:
                classes.append("path")
            if is_final:
                classes.append("final")
            content += (
                f'<section class="{" ".join(classes)}">'
                f"<h2>칸 {index}</h2>"
            )
            if entry is None:
                content += '<p class="null">비어 있음</p></section>'
                continue

            safe_url = html.escape(entry.key)
            safe_code = html.escape(entry.value)
            safe_link = html.escape(
                self._short_url(entry.value, shortener.backend),
                quote=True,
            )
            if record is None:
                raise RuntimeError("occupied slot is missing its placement record")
            probe_path = " → ".join(str(slot) for slot in record.probe_indices)
            collision_path = (
                ", ".join(str(slot) for slot in record.collision_indices)
                if record.collision_indices
                else "없음"
            )
            content += (
                f"<p><strong>원래 URL:</strong> <code>{safe_url}</code></p>"
                f"<p><strong>단축 코드:</strong> <code>{safe_code}</code></p>"
                f'<p><strong>단축 링크:</strong> <a href="{safe_link}">'
                f"{safe_link}</a></p>"
                f"<p>최초 해시값: {record.initial_index}</p>"
                f'<div class="slot path"><strong>실제 탐색한 칸 순서:</strong> '
                f"{probe_path}</div>"
                f"<p>충돌한 칸: {collision_path}</p>"
                f"<p>최종 저장 위치: {record.final_index}</p>"
                f"<p>탐색 횟수: {record.probes}</p>"
                f"<p>기록 용량: {record.capacity}</p>"
                '<details><summary>호너 해시 계산 보기</summary>'
                "<table><thead><tr><th>문자</th><th>문자 코드</th>"
                "<th>이전 해시값</th><th>계산식</th><th>계산 결과</th>"
                "</tr></thead><tbody>"
            )
            for step in table.hash_steps(entry.key):
                safe_character = html.escape(step.character)
                content += (
                    "<tr>"
                    f"<td><code>{safe_character}</code></td>"
                    f"<td>{step.codepoint}</td>"
                    f"<td>{step.previous_hash}</td>"
                    f"<td>(31 × {step.previous_hash} + {step.codepoint}) "
                    f"% {step.capacity}</td>"
                    f"<td>{step.result}</td>"
                    "</tr>"
                )
            content += "</tbody></table></details></section>"

        return self._page("선형 탐지 해시 테이블", content)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the URL shortener web server.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    server = ShortenerHTTPServer((args.host, args.port))
    print(f"Serving on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
