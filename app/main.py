from fastapi import FastAPI

app = FastAPI(title="P-Project Backend", version="0.1.0")


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hello World"}
