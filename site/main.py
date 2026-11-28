from pathlib import Path

import rd

INDEX = Path("templates/index.html").read_text()


@rd.get("/")
async def index(r):
    return rd.html(INDEX)


rd.run(reload=True)
