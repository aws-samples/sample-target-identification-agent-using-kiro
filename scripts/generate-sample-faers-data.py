#!/usr/bin/env python3
"""
Generate Sample FAERS Data for Testing

This script creates realistic sample FAERS data files in pipe-delimited format
for testing the ETL pipeline and data validation.
"""

import pandas as pd
import random
from datetime import datetime, timedelta
import argparse
import os
# Removed unused imports


class FAERSSampleDataGenerator:
    """Generate sample FAERS data for testing"""

    def __init__(self, num_cases: int = 1000):
        self.num_cases = num_cases
        self.primary_ids = [f"SAMPLE{i:06d}" for i in range(1, num_cases + 1)]
        self.case_ids = [f"CASE{i:06d}" for i in range(1, num_cases + 1)]

        # Sample drug names for testing
        self.sample_drugs = [
            "HERCEPTIN",
            "TRASTUZUMAB",
            "DOXORUBICIN",
            "ADRIAMYCIN",
            "CYCLOPHOSPHAMIDE",
            "CYTOXAN",
            "PACLITAXEL",
            "TAXOL",
            "CARBOPLATIN",
            "PARAPLATIN",
            "BEVACIZUMAB",
            "AVASTIN",
            "PERTUZUMAB",
            "PERJETA",
            "LAPATINIB",
            "TYKERB",
        ]

        # Sample adverse events
        self.sample_adverse_events = [
            "Cardiomyopathy",
            "Cardiac failure",
            "Ejection fraction decreased",
            "Myocardial infarction",
            "Arrhythmia",
            "Hypertension",
            "Nausea",
            "Vomiting",
            "Fatigue",
            "Alopecia",
            "Neutropenia",
            "Thrombocytopenia",
            "Anemia",
            "Peripheral neuropathy",
            "Diarrhea",
            "Constipation",
            "Rash",
            "Fever",
        ]

        # Sample countries
        self.sample_countries = [
            "US",
            "CA",
            "GB",
            "DE",
            "FR",
            "JP",
            "AU",
            "IT",
            "ES",
            "NL",
        ]

    def generate_demo_data(self) -> pd.DataFrame:
        """Generate DEMO (demographics) sample data"""
        data = []

        for i, (primary_id, case_id) in enumerate(zip(self.primary_ids, self.case_ids)):
            # Generate random demographics
            age = random.randint(18, 85)
            age_grp = "A" if age < 65 else "E"  # Adult or Elderly
            sex = random.choice(["M", "F"])
            weight = random.randint(45, 120)

            # Generate random dates
            base_date = datetime(2024, 1, 1)
            event_date = base_date + timedelta(days=random.randint(0, 90))

            record = {
                "primaryid": primary_id,
                "caseid": case_id,
                "caseversion": "1",
                "i_f_code": random.choice(["I", "F"]),
                "event_dt": event_date.strftime("%Y%m%d"),
                "mfr_dt": (event_date + timedelta(days=random.randint(1, 30))).strftime(
                    "%Y%m%d"
                ),
                "init_fda_dt": (
                    event_date + timedelta(days=random.randint(1, 45))
                ).strftime("%Y%m%d"),
                "fda_dt": (event_date + timedelta(days=random.randint(1, 60))).strftime(
                    "%Y%m%d"
                ),
                "rept_cod": random.choice(["EXP", "SER", "OTH"]),
                "auth_num": f"AUTH{random.randint(1000, 9999)}",
                "mfr_num": f"MFR{random.randint(1000, 9999)}",
                "mfr_sndr": f"MANUFACTURER_{random.randint(1, 50)}",
                "lit_ref": ""
                if random.random() > 0.1
                else f"Literature Reference {random.randint(1, 100)}",
                "age": str(age),
                "age_cod": "YR",
                "age_grp": age_grp,
                "sex": sex,
                "e_sub": random.choice(["Y", "N"]),
                "wt": str(weight),
                "wt_cod": "KG",
                "rept_dt": event_date.strftime("%Y%m%d"),
                "to_mfr": random.choice(["Y", "N"]),
                "occp_cod": random.choice(["MD", "PH", "RN", "CN", "OT", "UNK"]),
                "reporter_country": random.choice(self.sample_countries),
                "occr_country": random.choice(self.sample_countries),
            }
            data.append(record)

        return pd.DataFrame(data)

    def generate_drug_data(self) -> pd.DataFrame:
        """Generate DRUG sample data"""
        data = []

        for primary_id, case_id in zip(self.primary_ids, self.case_ids):
            # Each case can have 1-4 drugs
            num_drugs = random.randint(1, 4)

            for drug_seq in range(1, num_drugs + 1):
                drug_name = random.choice(self.sample_drugs)

                # Determine role - first drug is usually primary suspect
                if drug_seq == 1:
                    role_cod = "PS"  # Primary suspect
                else:
                    role_cod = random.choice(
                        ["SS", "C", "I"]
                    )  # Secondary suspect, Concomitant, Interacting

                record = {
                    "primaryid": primary_id,
                    "caseid": case_id,
                    "drug_seq": str(drug_seq),
                    "role_cod": role_cod,
                    "drugname": drug_name,
                    "prod_ai": drug_name.replace("HERCEPTIN", "TRASTUZUMAB").replace(
                        "ADRIAMYCIN", "DOXORUBICIN"
                    ),
                    "val_vbm": random.choice(["1", "2", "3"]),
                    "route": random.choice(["IV", "PO", "IM", "SC", "TOP"]),
                    "dose_vbm": f"{random.randint(1, 1000)} MG",
                    "cum_dose_chr": f"{random.randint(100, 10000)}",
                    "cum_dose_unit": "MG",
                    "dechal": random.choice(["1", "2", "3", "N"]),
                    "rechal": random.choice(["1", "2", "3", "N"]),
                    "lot_num": f"LOT{random.randint(1000, 9999)}"
                    if random.random() > 0.7
                    else "",
                    "exp_dt": (
                        datetime(2025, 1, 1) + timedelta(days=random.randint(0, 365))
                    ).strftime("%Y%m%d"),
                    "nda_num": f"NDA{random.randint(10000, 99999)}"
                    if random.random() > 0.5
                    else "",
                    "dose_amt": str(random.randint(1, 1000)),
                    "dose_unit": random.choice(["MG", "ML", "MCG", "G"]),
                    "dose_form": random.choice(
                        ["INJECTION", "TABLET", "CAPSULE", "SOLUTION"]
                    ),
                    "dose_freq": random.choice(["QD", "BID", "TID", "QID", "PRN"]),
                }
                data.append(record)

        return pd.DataFrame(data)

    def generate_reac_data(self) -> pd.DataFrame:
        """Generate REAC (reactions) sample data"""
        data = []

        for primary_id, case_id in zip(self.primary_ids, self.case_ids):
            # Each case can have 1-5 adverse events
            num_reactions = random.randint(1, 5)
            selected_events = random.sample(
                self.sample_adverse_events,
                min(num_reactions, len(self.sample_adverse_events)),
            )

            for adverse_event in selected_events:
                record = {
                    "primaryid": primary_id,
                    "caseid": case_id,
                    "pt": adverse_event,
                    "drug_rec_act": random.choice(
                        ["", "Drug withdrawn", "Dose reduced", "Dose not changed"]
                    ),
                }
                data.append(record)

        return pd.DataFrame(data)

    def generate_outc_data(self) -> pd.DataFrame:
        """Generate OUTC (outcomes) sample data"""
        data = []

        for primary_id, case_id in zip(self.primary_ids, self.case_ids):
            # Each case can have 0-3 outcomes
            num_outcomes = random.randint(0, 3)

            if num_outcomes > 0:
                possible_outcomes = ["DE", "LT", "HO", "DS", "CA", "RI", "OT"]
                selected_outcomes = random.sample(
                    possible_outcomes, min(num_outcomes, len(possible_outcomes))
                )

                for outcome in selected_outcomes:
                    record = {
                        "primaryid": primary_id,
                        "caseid": case_id,
                        "outc_cod": outcome,
                    }
                    data.append(record)

        return pd.DataFrame(data)

    def generate_rpsr_data(self) -> pd.DataFrame:
        """Generate RPSR (report sources) sample data"""
        data = []

        for primary_id, case_id in zip(self.primary_ids, self.case_ids):
            record = {
                "primaryid": primary_id,
                "caseid": case_id,
                "rpsr_cod": random.choice(["MD", "PH", "OT", "LW", "CN", "UNK"]),
            }
            data.append(record)

        return pd.DataFrame(data)

    def generate_ther_data(self) -> pd.DataFrame:
        """Generate THER (therapy dates) sample data"""
        data = []

        # Get drug data to reference drug sequences
        drug_df = self.generate_drug_data()

        for _, drug_row in drug_df.iterrows():
            # Not all drugs have therapy date information
            if random.random() > 0.3:  # 70% chance of having therapy dates
                start_date = datetime(2024, 1, 1) + timedelta(
                    days=random.randint(0, 90)
                )
                duration_days = random.randint(1, 365)
                end_date = start_date + timedelta(days=duration_days)

                record = {
                    "primaryid": drug_row["primaryid"],
                    "caseid": drug_row["caseid"],
                    "dsg_drug_seq": drug_row["drug_seq"],
                    "start_dt": start_date.strftime("%Y%m%d"),
                    "end_dt": end_date.strftime("%Y%m%d"),
                    "dur": str(duration_days),
                    "dur_cod": "DY",
                }
                data.append(record)

        return pd.DataFrame(data)

    def generate_indi_data(self) -> pd.DataFrame:
        """Generate INDI (indications) sample data"""
        data = []

        # Sample indications
        sample_indications = [
            "Breast cancer",
            "Lung cancer",
            "Colorectal cancer",
            "Ovarian cancer",
            "Gastric cancer",
            "Pancreatic cancer",
            "Lymphoma",
            "Leukemia",
            "Hypertension",
            "Diabetes mellitus",
            "Hyperlipidemia",
            "Arthritis",
        ]

        # Get drug data to reference drug sequences
        drug_df = self.generate_drug_data()

        for _, drug_row in drug_df.iterrows():
            # Each drug can have 1-2 indications
            num_indications = random.randint(1, 2)
            selected_indications = random.sample(
                sample_indications, min(num_indications, len(sample_indications))
            )

            for indication in selected_indications:
                record = {
                    "primaryid": drug_row["primaryid"],
                    "caseid": drug_row["caseid"],
                    "indi_drug_seq": drug_row["drug_seq"],
                    "indi_pt": indication,
                }
                data.append(record)

        return pd.DataFrame(data)

    def generate_all_files(
        self, output_dir: str, year: str = "2024", quarter: str = "Q1"
    ):
        """Generate all FAERS sample files"""
        os.makedirs(output_dir, exist_ok=True)

        file_generators = {
            "DEMO": self.generate_demo_data,
            "DRUG": self.generate_drug_data,
            "REAC": self.generate_reac_data,
            "OUTC": self.generate_outc_data,
            "RPSR": self.generate_rpsr_data,
            "THER": self.generate_ther_data,
            "INDI": self.generate_indi_data,
        }

        for file_type, generator in file_generators.items():
            print(f"Generating {file_type} data...")
            df = generator()

            # Save as pipe-delimited file
            filename = f"{file_type}{year[-2:]}{quarter}.txt"
            filepath = os.path.join(output_dir, filename)

            df.to_csv(filepath, sep="|", index=False, na_rep="")
            print(f"Created {filepath} with {len(df)} records")

        print(f"\nSample FAERS data generated in {output_dir}")
        print(f"Files created for {year} {quarter} with {self.num_cases} cases")


def main():
    """Main function to generate sample FAERS data"""
    parser = argparse.ArgumentParser(
        description="Generate sample FAERS data for testing"
    )
    parser.add_argument(
        "--output-dir",
        default="./sample-faers-data",
        help="Output directory for sample files",
    )
    parser.add_argument(
        "--num-cases", type=int, default=1000, help="Number of sample cases to generate"
    )
    parser.add_argument("--year", default="2024", help="Year for sample data")
    parser.add_argument("--quarter", default="Q1", help="Quarter for sample data")

    args = parser.parse_args()

    # Generate sample data
    generator = FAERSSampleDataGenerator(args.num_cases)
    generator.generate_all_files(args.output_dir, args.year, args.quarter)


if __name__ == "__main__":
    main()
