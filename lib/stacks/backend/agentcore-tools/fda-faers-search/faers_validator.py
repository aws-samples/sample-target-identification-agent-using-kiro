"""
FAERS Data Validation Module

This module provides comprehensive validation for FAERS data files to ensure
data quality and consistency before processing and querying.
"""

import pandas as pd
import re
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class FAERSDataValidator:
    """Validates FAERS data files for structure, format, and data quality"""

    # Expected FAERS file structures and validation rules
    VALIDATION_RULES = {
        "DEMO": {
            "required_columns": ["primaryid", "caseid"],
            "date_columns": ["event_dt", "mfr_dt", "init_fda_dt", "fda_dt", "rept_dt"],
            "numeric_columns": ["age", "wt"],
            "code_columns": {
                "i_f_code": ["I", "F"],  # Initial or Follow-up
                "rept_cod": ["EXP", "SER", "OTH"],  # Report type codes
                "age_cod": ["YR", "MON", "WK", "DY", "HR", "MIN", "DEC", "UNK"],
                "age_grp": ["N", "I", "C", "A", "E"],  # Age groups
                "sex": ["M", "F", "UNK"],
                "e_sub": ["Y", "N"],  # Expedited report
                "wt_cod": ["KG", "LB", "GR", "OZ"],
                "to_mfr": ["Y", "N"],
                "occp_cod": ["MD", "PH", "RN", "CN", "OT", "UNK"],
            },
            "max_lengths": {
                "primaryid": 20,
                "caseid": 20,
                "mfr_sndr": 100,
                "lit_ref": 500,
                "reporter_country": 2,
                "occr_country": 2,
            },
        },
        "DRUG": {
            "required_columns": ["primaryid", "caseid", "drug_seq"],
            "date_columns": ["exp_dt"],
            "numeric_columns": ["drug_seq", "dose_amt"],
            "code_columns": {
                "role_cod": [
                    "PS",
                    "SS",
                    "C",
                    "I",
                ],  # Primary suspect, Secondary suspect, Concomitant, Interacting
                "val_vbm": ["1", "2", "3"],  # Verbatim validation
                "dechal": ["1", "2", "3", "N"],  # Dechallenge
                "rechal": ["1", "2", "3", "N"],  # Rechallenge
            },
            "max_lengths": {
                "primaryid": 20,
                "caseid": 20,
                "drugname": 250,
                "prod_ai": 250,
                "route": 50,
                "dose_vbm": 100,
                "cum_dose_chr": 50,
                "cum_dose_unit": 50,
                "lot_num": 50,
                "nda_num": 20,
                "dose_unit": 50,
                "dose_form": 50,
                "dose_freq": 50,
            },
        },
        "REAC": {
            "required_columns": ["primaryid", "caseid", "pt"],
            "max_lengths": {
                "primaryid": 20,
                "caseid": 20,
                "pt": 100,  # Preferred Term
                "drug_rec_act": 250,
            },
        },
        "OUTC": {
            "required_columns": ["primaryid", "caseid"],
            "code_columns": {
                "outc_cod": [
                    "DE",
                    "LT",
                    "HO",
                    "DS",
                    "CA",
                    "RI",
                    "OT",
                ]  # Death, Life-threatening, Hospitalization, etc.
            },
            "max_lengths": {"primaryid": 20, "caseid": 20},
        },
        "RPSR": {
            "required_columns": ["primaryid", "caseid"],
            "code_columns": {
                "rpsr_cod": ["MD", "PH", "OT", "LW", "CN", "UNK"]  # Reporter types
            },
            "max_lengths": {"primaryid": 20, "caseid": 20},
        },
        "THER": {
            "required_columns": ["primaryid", "caseid"],
            "date_columns": ["start_dt", "end_dt"],
            "numeric_columns": ["dsg_drug_seq", "dur"],
            "code_columns": {"dur_cod": ["YR", "MON", "WK", "DY", "HR", "MIN", "UNK"]},
            "max_lengths": {"primaryid": 20, "caseid": 20},
        },
        "INDI": {
            "required_columns": ["primaryid", "caseid"],
            "numeric_columns": ["indi_drug_seq"],
            "max_lengths": {
                "primaryid": 20,
                "caseid": 20,
                "indi_pt": 100,  # Indication Preferred Term
            },
        },
    }

    def __init__(self):
        """Initialize the validator"""
        self.validation_errors = []
        self.validation_warnings = []

    def validate_file_structure(self, df: pd.DataFrame, file_type: str) -> bool:
        """Validate the basic structure of a FAERS file"""
        if file_type not in self.VALIDATION_RULES:
            self.validation_errors.append(f"Unknown file type: {file_type}")
            return False

        rules = self.VALIDATION_RULES[file_type]

        # Check required columns
        required_cols = rules.get("required_columns", [])
        missing_cols = set(required_cols) - set(df.columns)
        if missing_cols:
            self.validation_errors.append(f"Missing required columns: {missing_cols}")
            return False

        # Check for empty dataframe
        if df.empty:
            self.validation_errors.append(f"File {file_type} is empty")
            return False

        return True

    def validate_data_types(self, df: pd.DataFrame, file_type: str) -> bool:
        """Validate data types and formats"""
        rules = self.VALIDATION_RULES[file_type]
        is_valid = True

        # Validate date columns
        date_cols = rules.get("date_columns", [])
        for col in date_cols:
            if col in df.columns:
                invalid_dates = self._validate_date_column(df[col], col)
                if invalid_dates > 0:
                    self.validation_warnings.append(
                        f"Column {col} has {invalid_dates} invalid date values"
                    )

        # Validate numeric columns
        numeric_cols = rules.get("numeric_columns", [])
        for col in numeric_cols:
            if col in df.columns:
                invalid_numbers = self._validate_numeric_column(df[col], col)
                if invalid_numbers > 0:
                    self.validation_warnings.append(
                        f"Column {col} has {invalid_numbers} invalid numeric values"
                    )

        # Validate code columns
        code_cols = rules.get("code_columns", {})
        for col, valid_codes in code_cols.items():
            if col in df.columns:
                invalid_codes = self._validate_code_column(df[col], col, valid_codes)
                if invalid_codes > 0:
                    self.validation_warnings.append(
                        f"Column {col} has {invalid_codes} invalid code values"
                    )

        # Validate field lengths
        max_lengths = rules.get("max_lengths", {})
        for col, max_len in max_lengths.items():
            if col in df.columns:
                long_values = self._validate_field_length(df[col], col, max_len)
                if long_values > 0:
                    self.validation_warnings.append(
                        f"Column {col} has {long_values} values exceeding max length {max_len}"
                    )

        return is_valid

    def validate_data_quality(self, df: pd.DataFrame, file_type: str) -> bool:
        """Validate data quality and consistency"""
        is_valid = True

        # Check for duplicate primary keys
        if "primaryid" in df.columns:
            duplicates = df["primaryid"].duplicated().sum()
            if duplicates > 0:
                self.validation_warnings.append(
                    f"Found {duplicates} duplicate primaryid values"
                )

        # File-specific validations
        if file_type == "DEMO":
            is_valid &= self._validate_demo_quality(df)
        elif file_type == "DRUG":
            is_valid &= self._validate_drug_quality(df)
        elif file_type == "REAC":
            is_valid &= self._validate_reac_quality(df)

        return is_valid

    def validate_cross_file_consistency(
        self, files_data: Dict[str, pd.DataFrame]
    ) -> bool:
        """Validate consistency across multiple FAERS files"""
        is_valid = True

        # Get all primary IDs from each file
        primary_ids = {}
        for file_type, df in files_data.items():
            if "primaryid" in df.columns:
                primary_ids[file_type] = set(df["primaryid"].unique())

        # Check that all files have consistent primary IDs
        if len(primary_ids) > 1:
            all_ids = set.union(*primary_ids.values())
            for file_type, ids in primary_ids.items():
                missing_ids = all_ids - ids
                if missing_ids:
                    self.validation_warnings.append(
                        f"File {file_type} missing {len(missing_ids)} primary IDs found in other files"
                    )

        # Validate drug sequence consistency between DRUG and related files
        if "DRUG" in files_data and "THER" in files_data:
            drug_seqs = set(files_data["DRUG"]["drug_seq"].unique())
            ther_seqs = set(files_data["THER"]["dsg_drug_seq"].unique())
            missing_seqs = ther_seqs - drug_seqs
            if missing_seqs:
                self.validation_warnings.append(
                    f"THER file references {len(missing_seqs)} drug sequences not found in DRUG file"
                )

        return is_valid

    def _validate_date_column(self, series: pd.Series, col_name: str) -> int:
        """Validate date format (YYYYMMDD or YYYYMM)"""
        invalid_count = 0
        date_pattern = re.compile(r"^\d{6,8}$")  # 6-8 digits for YYYYMM or YYYYMMDD

        for value in series.dropna():
            if not date_pattern.match(str(value)):
                invalid_count += 1
            else:
                # Additional validation for reasonable date ranges
                try:
                    date_str = str(value)
                    if len(date_str) == 8:  # YYYYMMDD
                        year = int(date_str[:4])
                        month = int(date_str[4:6])
                        day = int(date_str[6:8])
                        if not (
                            1900 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31
                        ):
                            invalid_count += 1
                    elif len(date_str) == 6:  # YYYYMM
                        year = int(date_str[:4])
                        month = int(date_str[4:6])
                        if not (1900 <= year <= 2030 and 1 <= month <= 12):
                            invalid_count += 1
                except ValueError:
                    invalid_count += 1

        return invalid_count

    def _validate_numeric_column(self, series: pd.Series, col_name: str) -> int:
        """Validate numeric values"""
        invalid_count = 0

        for value in series.dropna():
            try:
                float(value)
            except (ValueError, TypeError):
                invalid_count += 1

        return invalid_count

    def _validate_code_column(
        self, series: pd.Series, col_name: str, valid_codes: List[str]
    ) -> int:
        """Validate code values against allowed values"""
        invalid_count = 0

        for value in series.dropna():
            if str(value).upper() not in [code.upper() for code in valid_codes]:
                invalid_count += 1

        return invalid_count

    def _validate_field_length(
        self, series: pd.Series, col_name: str, max_length: int
    ) -> int:
        """Validate field length constraints"""
        invalid_count = 0

        for value in series.dropna():
            if len(str(value)) > max_length:
                invalid_count += 1

        return invalid_count

    def _validate_demo_quality(self, df: pd.DataFrame) -> bool:
        """Validate DEMO file specific quality rules"""
        is_valid = True

        # Check age consistency
        if "age" in df.columns and "age_grp" in df.columns:
            age_group_ranges = {
                "N": (0, 0.08),  # Neonate: 0-1 month
                "I": (0.08, 2),  # Infant: 1 month - 2 years
                "C": (2, 12),  # Child: 2-12 years
                "A": (12, 65),  # Adult: 12-65 years
                "E": (65, 150),  # Elderly: 65+ years
            }

            inconsistent_ages = 0
            for _, row in df.iterrows():
                if pd.notna(row["age"]) and pd.notna(row["age_grp"]):
                    try:
                        age = float(row["age"])
                        age_grp = row["age_grp"]
                        if age_grp in age_group_ranges:
                            min_age, max_age = age_group_ranges[age_grp]
                            if not (min_age <= age <= max_age):
                                inconsistent_ages += 1
                    except (ValueError, TypeError):
                        continue

            if inconsistent_ages > 0:
                self.validation_warnings.append(
                    f"Found {inconsistent_ages} records with inconsistent age and age_grp values"
                )

        return is_valid

    def _validate_drug_quality(self, df: pd.DataFrame) -> bool:
        """Validate DRUG file specific quality rules"""
        is_valid = True

        # Check that primary suspect drugs exist
        if "role_cod" in df.columns:
            primary_suspects = df[df["role_cod"] == "PS"]
            if primary_suspects.empty:
                self.validation_warnings.append("No primary suspect drugs found")

        # Validate drug name consistency
        if "drugname" in df.columns and "prod_ai" in df.columns:
            empty_drug_names = df["drugname"].isna().sum()

            if empty_drug_names > len(df) * 0.1:  # More than 10% empty
                self.validation_warnings.append(
                    f"High percentage of empty drug names: {empty_drug_names}/{len(df)}"
                )

        return is_valid

    def _validate_reac_quality(self, df: pd.DataFrame) -> bool:
        """Validate REAC file specific quality rules"""
        is_valid = True

        # Check for empty adverse event terms
        if "pt" in df.columns:
            empty_terms = df["pt"].isna().sum()
            if empty_terms > 0:
                self.validation_warnings.append(
                    f"Found {empty_terms} records with empty adverse event terms"
                )

        return is_valid

    def get_validation_report(self) -> Dict[str, Any]:
        """Get comprehensive validation report"""
        return {
            "errors": self.validation_errors,
            "warnings": self.validation_warnings,
            "error_count": len(self.validation_errors),
            "warning_count": len(self.validation_warnings),
            "is_valid": len(self.validation_errors) == 0,
        }

    def reset_validation_state(self):
        """Reset validation errors and warnings"""
        self.validation_errors = []
        self.validation_warnings = []


def validate_faers_files(files_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    Validate multiple FAERS files and return comprehensive report

    Args:
        files_data: Dictionary mapping file types to DataFrames

    Returns:
        Validation report with errors, warnings, and recommendations
    """
    validator = FAERSDataValidator()

    # Validate each file individually
    file_reports = {}
    for file_type, df in files_data.items():
        validator.reset_validation_state()

        # Run all validations
        structure_valid = validator.validate_file_structure(df, file_type)
        types_valid = validator.validate_data_types(df, file_type)
        quality_valid = validator.validate_data_quality(df, file_type)

        file_reports[file_type] = validator.get_validation_report()
        file_reports[file_type]["structure_valid"] = structure_valid
        file_reports[file_type]["types_valid"] = types_valid
        file_reports[file_type]["quality_valid"] = quality_valid

    # Cross-file validation
    validator.reset_validation_state()
    validator.validate_cross_file_consistency(files_data)
    cross_file_report = validator.get_validation_report()

    # Compile overall report
    total_errors = (
        sum(report["error_count"] for report in file_reports.values())
        + cross_file_report["error_count"]
    )
    total_warnings = (
        sum(report["warning_count"] for report in file_reports.values())
        + cross_file_report["warning_count"]
    )

    return {
        "overall_valid": total_errors == 0,
        "total_errors": total_errors,
        "total_warnings": total_warnings,
        "file_reports": file_reports,
        "cross_file_report": cross_file_report,
        "recommendations": _generate_recommendations(file_reports, cross_file_report),
    }


def _generate_recommendations(
    file_reports: Dict[str, Any], cross_file_report: Dict[str, Any]
) -> List[str]:
    """Generate recommendations based on validation results"""
    recommendations = []

    # Check for common issues
    high_warning_files = [
        file_type
        for file_type, report in file_reports.items()
        if report["warning_count"] > 10
    ]

    if high_warning_files:
        recommendations.append(
            f"Files with high warning counts ({', '.join(high_warning_files)}) may need data cleaning"
        )

    # Check for missing files
    expected_files = {"DEMO", "DRUG", "REAC", "OUTC"}
    missing_files = expected_files - set(file_reports.keys())
    if missing_files:
        recommendations.append(
            f"Consider including missing FAERS files: {', '.join(missing_files)}"
        )

    # Cross-file consistency recommendations
    if cross_file_report["warning_count"] > 0:
        recommendations.append(
            "Review cross-file consistency issues to ensure data integrity"
        )

    return recommendations
