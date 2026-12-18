import json
import sys
from pathlib import Path
from vriddhi_2050_engine import run_vriddhi_2050_suite

BASE_DIR = Path(__file__).resolve().parent.parent
TAXONOMY = json.loads((BASE_DIR / "data" / "vriddhi_global_taxonomy.json").read_text(encoding="utf-8"))


def route_global_client(
    client_name: str,
    website: str,
    model: str = "B2C",
    vertical: str = "Healthcare & Aesthetics",
    region: str = "India",
    phone: str = "918121921246",
) -> dict:
    model_key = model.upper() if model.upper() in TAXONOMY["models"] else "B2C"
    reg_cfg = TAXONOMY["regions"].get(region, TAXONOMY["regions"]["India"])
    lead = {
        "client_name": client_name,
        "source": TAXONOMY["models"][model_key]["sources"][0],
        "vertical": f"{model_key} | {vertical}",
        "country": region,
        "website": website,
        "has_gmb": model_key in ("B2C", "B2B"),
        "rating": 4.2,
        "reviews": 15,
        "has_whatsapp_auto": False,
        "has_linkedin_presence": model_key == "B2B",
        "phone": phone,
    }
    res = run_vriddhi_2050_suite(lead, currency=reg_cfg["currency"])
    res["business_model"] = model_key
    res["model_blueprint"] = TAXONOMY["models"][model_key]
    res["region_billing"] = reg_cfg
    return res


if __name__ == "__main__":
    cname = sys.argv[1] if len(sys.argv) > 1 else "Global Multi-Model Demo Client"
    site = sys.argv[2] if len(sys.argv) > 2 else "https://yuvaedu.org"
    mod = sys.argv[3] if len(sys.argv) > 3 else "B2C"
    vert = sys.argv[4] if len(sys.argv) > 4 else "Education & EdTech"
    reg = sys.argv[5] if len(sys.argv) > 5 else "India"
    print(json.dumps(route_global_client(cname, site, mod, vert, reg), indent=2))
