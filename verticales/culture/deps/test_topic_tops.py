import pandas as pd
import requests


TOPIC_ID = "69f2fca0f4f30af95d4bab8a"
DATASETS_CATALOG_ID = "f868cca6-8da1-4369-a78d-47463f19a9a3"


# -------------------------------------------------------------
# 1. Récupération des IDs des datasets du topic
# -------------------------------------------------------------

url = (
    f"https://www.data.gouv.fr/api/2/topics/{TOPIC_ID}"
    "/elements/?class=Dataset&page_size=100"
)

dataset_ids = []

while url:
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    payload = response.json()

    dataset_ids.extend(
        element["element"]["id"]
        for element in payload.get("data", [])
        if element.get("element")
    )

    url = payload.get("next_page")


print(f"{len(dataset_ids)} datasets trouvés dans le topic")


# -------------------------------------------------------------
# 2. Chargement du même catalogue que le pipeline Culture
# -------------------------------------------------------------

print("Chargement du catalogue...")

datasets_catalog = pd.read_csv(
    (
        "https://www.data.gouv.fr/api/1/datasets/r/"
        f"{DATASETS_CATALOG_ID}"
    ),
    sep=";",
    dtype=str,
    usecols=[
        "id",
        "title",
        "slug",
        "organization_id",
        "created_at",
        "metric.reuses",
        "metric.resources_downloads",
    ],
)


# -------------------------------------------------------------
# 3. Filtrage sur les datasets du topic
# -------------------------------------------------------------

datasets_catalog = datasets_catalog.loc[
    datasets_catalog["id"].isin(dataset_ids)
].copy()

print(
    f"{len(datasets_catalog)} datasets du topic "
    "retrouvés dans le catalogue"
)


# -------------------------------------------------------------
# 4. Typage des colonnes utilisées pour les classements
# -------------------------------------------------------------

for column in [
    "metric.reuses",
    "metric.resources_downloads",
]:
    datasets_catalog[column] = pd.to_numeric(
        datasets_catalog[column],
        errors="coerce",
    ).fillna(0)

datasets_catalog["created_at"] = pd.to_datetime(
    datasets_catalog["created_at"],
    utc=True,
    errors="coerce",
)


# -------------------------------------------------------------
# 5. Calcul des tops
# -------------------------------------------------------------

metrics = {
    "top-datasets": "metric.resources_downloads",
    "top-reuses": "metric.reuses",
    "new-datasets": "created_at",
}


for top_type, column in metrics.items():

    # ID comme critère secondaire pour rendre les ex æquo stables
    top = datasets_catalog.sort_values(
        by=[column, "id"],
        ascending=[False, True],
    ).head(3)

    print(f"\n{top_type}")

    for idx, (_, row) in enumerate(top.iterrows(), start=1):
        print(
            idx,
            row["title"],
            f"({row['id']})",
            "—",
            row[column],
        )