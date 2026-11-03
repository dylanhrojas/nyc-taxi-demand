import json
import re
from pathlib import Path

import fsspec
import pyarrow.parquet as pq


def get_stats(pf: pq.ParquetFile):
    md = pf.metadata
    stats = {}

    for rg in range(md.num_row_groups):
        rg_md = md.row_group(rg)
        for c in range(rg_md.num_columns):
            col = rg_md.column(c)
            s = stats.setdefault(
                col.path_in_schema,
                {
                    "min": None,
                    "max": None,
                    "null_count": 0,
                    "status": "ok",
                    "complete": True,
                },
            )
            st = col.statistics
            if st is None:
                s["status"] = "no stats"
                s["complete"] = False
                continue
            if st.null_count is not None:
                s["null_count"] += st.null_count
            if st.has_min_max:
                s["min"] = st.min if s["min"] is None else min(s["min"], st.min)
                s["max"] = st.max if s["max"] is None else max(s["max"], st.max)
            else:
                s["status"] = "no min/max"
                s["complete"] = False

    for s in stats.values():
        for k in ("min", "max"):
            if s[k] is not None:
                s[k] = str(s[k])
    return stats


urls_path = Path("..") / "docs" / "urls.txt"
urls = []

with open(urls_path) as f:
    for url in f:
        urls.append(url.rstrip())

fs = fsspec.filesystem("http")
results = {}
for u in urls:
    key = re.search(r"\d{4}-\d{2}", u).group()
    results[key] = {"url": u, "status": "ok", "error": None}
    try:
        with fs.open(u, "rb") as f:
            pf = pq.ParquetFile(f)
            results[key]["file_size_bytes"] = f.details["size"]

            results[key]["read_cost"] = {
                "bytes_fetched": f.cache.total_requested_bytes,
                "pct_of_file": round(
                    (f.cache.total_requested_bytes / results[key]["file_size_bytes"])
                    * 100,
                    2,
                ),
                "block_size": f.cache.blocksize,
            }

            results[key]["metadata"] = {
                "num_rows": pf.metadata.num_rows,
                "num_row_groups": pf.metadata.num_row_groups,
                "created_by": pf.metadata.created_by,
            }

            results[key]["schema"] = {
                name: str(typ)
                for name, typ in zip(pf.schema_arrow.names, pf.schema_arrow.types)
            }

            results[key]["stats"] = get_stats(pf)

    except Exception as e:
        results[key]["status"] = "unreadable"
        results[key]["error"] = f"{type(e).__name__}: {e}"

json_path = Path("..") / "docs" / "schema_raw.json"
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)
