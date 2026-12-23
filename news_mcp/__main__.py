"""Run the news MCP server: python -m news_mcp --host 0.0.0.0 --port 8000."""

import argparse

from news_mcp.server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Keyless RSS news MCP server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    mcp.run(transport="streamable-http", host=args.host, port=args.port, stateless_http=True)


if __name__ == "__main__":
    main()
