from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(title="Evently API", version="0.1.0")
