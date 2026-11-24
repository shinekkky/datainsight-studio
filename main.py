"""DataInsight Studio 入口。

等价于：uvicorn backend.api.main:app --port 8020
"""
import uvicorn


def main() -> None:
    uvicorn.run("backend.api.main:app", host="127.0.0.1", port=8020, reload=True)


if __name__ == "__main__":
    main()
