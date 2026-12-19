"""Market definitions for Market Mood.

Every ticker list has fallbacks. The weekly audit reports any symbol that
stopped returning data so it can be replaced.
"""

LOOKBACK_YEARS = 10          # history fetched
ZSCORE_WINDOW = 252          # one trading year used to normalise each component
HISTORY_POINTS_COMPONENT = 260  # points kept per component chart (~1 year)

# Rating bands (same thresholds as the well-known fear & greed scale)
BANDS = [
    (0, 25, "extreme_fear"),
    (25, 45, "fear"),
    (45, 56, "neutral"),
    (56, 76, "greed"),
    (76, 101, "extreme_greed"),
]

US_BASKET = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "BRK-B", "JPM", "V", "UNH",
    "XOM", "JNJ", "PG", "MA", "HD", "AVGO", "LLY", "CVX", "MRK", "ABBV",
    "PEP", "KO", "COST", "WMT", "BAC", "CRM", "ADBE", "TMO", "MCD", "CSCO",
    "ACN", "ABT", "LIN", "DHR", "WFC", "NKE", "TXN", "NEE", "PM", "ORCL",
    "AMD", "INTC", "QCOM", "HON", "UPS", "CAT", "IBM", "GS", "BA", "GE",
]

SE_BASKET = [
    "ATCO-A.ST", "INVE-B.ST", "VOLV-B.ST", "ASSA-B.ST", "ERIC-B.ST", "HM-B.ST",
    "SEB-A.ST", "SHB-A.ST", "SWED-A.ST", "SAND.ST", "ABB.ST", "AZN.ST",
    "EVO.ST", "HEXA-B.ST", "ESSITY-B.ST", "ALFA.ST", "SKF-B.ST", "TELIA.ST",
    "BOL.ST", "SCA-B.ST", "EPI-A.ST", "NIBE-B.ST", "SAAB-B.ST", "TEL2-B.ST",
    "KINV-B.ST", "GETI-B.ST", "LIFCO-B.ST", "INDU-C.ST", "NDA-SE.ST", "SINCH.ST",
]
NO_BASKET = ["EQNR.OL", "DNB.OL", "TEL.OL", "MOWI.OL", "YAR.OL", "NHY.OL",
             "ORK.OL", "AKRBP.OL", "KOG.OL", "SUBC.OL"]
DK_BASKET = ["NOVO-B.CO", "MAERSK-B.CO", "DSV.CO", "ORSTED.CO", "CARL-B.CO",
             "DANSKE.CO", "COLO-B.CO", "VWS.CO", "GMAB.CO", "PNDORA.CO"]
FI_BASKET = ["NOKIA.HE", "NDA-FI.HE", "KNEBV.HE", "SAMPO.HE", "UPM.HE",
             "FORTUM.HE", "NESTE.HE", "STERV.HE", "WRT1V.HE", "ELISA.HE"]
IS_BASKET = ["ARION.IC", "ISB.IC", "KVIKA.IC", "HAGA.IC", "SIMINN.IC"]

# Country indices; first symbol that returns data wins.
NORDIC_COUNTRY_INDEX = {
    "SE": ["^OMX", "^OMXSPI"],
    "NO": ["OBX.OL", "OSEBX.OL"],
    "DK": ["^OMXC25", "^OMXC20"],
    "FI": ["^OMXH25"],
    "IS": ["^OMXI15", "^OMXIPI"],
}

MARKETS = {
    "us": {
        "name": {"en": "United States", "sv": "USA"},
        "benchmark": {"symbols": ["^GSPC"], "name": "S&P 500"},
        "basket": US_BASKET,
        "volatility": {"kind": "implied", "symbols": ["^VIX"], "name": "VIX"},
        "options": {"kind": "vix_term", "near": ["^VIX"], "far": ["^VIX3M"]},
        "safe_haven": {"kind": "etf", "symbols": ["TLT", "IEF"], "name": "US Treasuries (TLT)"},
        "junk": {"kind": "fred", "series": "BAMLH0A0HYM2", "fallback_etf": ["HYG", "IEF"],
                 "name": "US high yield spread"},
    },
    "nordic": {
        "name": {"en": "Nordics", "sv": "Norden"},
        "benchmark": {"composite": NORDIC_COUNTRY_INDEX, "symbols": ["^OMXN40"],
                      "name": "Nordic composite"},
        "basket": SE_BASKET[:15] + NO_BASKET + DK_BASKET + FI_BASKET + IS_BASKET,
        "volatility": {"kind": "realized"},
        "options": {"kind": "fx", "pairs": ["EURSEK=X", "EURNOK=X"]},
        "safe_haven": {"kind": "yield", "source": "riksbank", "series": "SEGVB10YC",
                       "duration": 8.0, "name": "Swedish 10y government bond"},
        "junk": {"kind": "fred", "series": "BAMLHE00EHYIOAS", "fallback_etf": ["IHYG.L", "IEAC.L"],
                 "name": "Euro high yield spread"},
    },
    "se": {
        "name": {"en": "Sweden", "sv": "Sverige"},
        "benchmark": {"symbols": ["^OMXSPI", "^OMX"], "name": "OMXSPI"},
        "basket": SE_BASKET,
        "volatility": {"kind": "realized"},
        "options": {"kind": "fx", "pairs": ["EURSEK=X"]},
        "safe_haven": {"kind": "yield", "source": "riksbank", "series": "SEGVB10YC",
                       "duration": 8.0, "name": "Swedish 10y government bond"},
        "junk": {"kind": "fred", "series": "BAMLHE00EHYIOAS", "fallback_etf": ["IHYG.L", "IEAC.L"],
                 "name": "Euro high yield spread"},
    },
}

COMPONENT_IDS = ["momentum", "strength", "breadth", "options", "volatility",
                 "safe_haven", "junk"]
