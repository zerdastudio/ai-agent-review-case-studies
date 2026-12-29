"""A duplicate farther away than an unrelated pair makes separation impossible."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import calibrate


class Model:
    model_id = "angles@2"
    vectors = {
        "original": [1.0, 0.0],
        "duplicate": [0.0, 1.0],
        "paraphrase": [0.96, 0.28],
        "unrelated": [0.6, 0.8],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def run(folder):
    result = await calibrate(
        Model(),
        duplicates=[("original", "duplicate")],
        paraphrases=[("original", "paraphrase")],
        unrelated=[("original", "unrelated")],
    )
    report = folder / "calibration.txt"
    report.write_text(result.report(), encoding="utf-8")
    print("Expected discriminates=False and a negative report: no threshold can update")
    print("the duplicate while adding the closer unrelated fact.")
    print(f"Got discriminates={result.discriminates}")
    print(report.read_text(encoding="utf-8"))
    return int(
        result.discriminates
        and result.worst("duplicates", max) >= result.worst("unrelated", min)
    )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
