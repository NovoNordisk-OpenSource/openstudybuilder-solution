import csv
import os

from .functions.utils import load_env
from .utils.importer import BaseImporter, open_file
from .utils.metrics import Metrics

# ---------------------------------------------------------------
# Env loading
# ---------------------------------------------------------------
#
API_BASE_URL = load_env("API_BASE_URL")
# Optional extra catalogues, imported after the main file. Skipped if unset or missing.
MDR_CT_CATALOGUES_PRIVATE = load_env("MDR_CT_CATALOGUES_PRIVATE", default="")


class CTCatalogues(BaseImporter):
    logging_name = "ct_catalogues"

    def __init__(self, api=None, metrics_inst=None):
        super().__init__(api=api, metrics_inst=metrics_inst)

    @open_file()
    def handle_ct_catalogues(self, csvfile):
        for row in csv.DictReader(csvfile):
            data = {
                "path": "ct/catalogues",
                "body": {
                    "name": row["NAME"],
                    "library_name": row["LIBRARY_NAME"],
                },
            }

            self.log.info(
                f"Add CT catalogue '{data['body']['name']}' "
                f"to library '{data['body']['library_name']}'"
            )

            self.api.post_to_api(data)

    def run(self):
        ct_catalogues = load_env("MDR_CT_CATALOGUES")
        self.log.info("Importing CT catalogues")

        self.handle_ct_catalogues(ct_catalogues)
        if os.path.isfile(MDR_CT_CATALOGUES_PRIVATE):
            self.handle_ct_catalogues(MDR_CT_CATALOGUES_PRIVATE)

        self.log.info("Done importing CT catalogues")


def main():
    metr = Metrics()
    migrator = CTCatalogues(metrics_inst=metr)
    migrator.run()
    metr.print()


if __name__ == "__main__":
    main()
