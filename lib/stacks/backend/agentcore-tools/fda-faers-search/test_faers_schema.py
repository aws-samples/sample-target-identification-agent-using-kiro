#!/usr/bin/env python3
"""
Test FAERS Schema and Data Validation

This script tests the FAERS data schema, validation rules, and ETL process
using sample data to ensure everything works correctly.
"""

import unittest
import pandas as pd
import os
import sys

# Add the current directory to Python path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from faers_validator import FAERSDataValidator, validate_faers_files


class TestFAERSSchema(unittest.TestCase):
    """Test FAERS data schema and validation"""

    def setUp(self):
        """Set up test data"""
        self.validator = FAERSDataValidator()

        # Create sample valid data for each file type
        self.sample_demo = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST002", "TEST003"],
                "caseid": ["CASE001", "CASE002", "CASE003"],
                "caseversion": ["1", "1", "1"],
                "i_f_code": ["I", "F", "I"],
                "event_dt": ["20240115", "20240116", "20240117"],
                "mfr_dt": ["20240120", "20240121", "20240122"],
                "init_fda_dt": ["20240125", "20240126", "20240127"],
                "fda_dt": ["20240130", "20240131", "20240201"],
                "rept_cod": ["EXP", "SER", "OTH"],
                "auth_num": ["AUTH001", "AUTH002", "AUTH003"],
                "mfr_num": ["MFR001", "MFR002", "MFR003"],
                "mfr_sndr": ["MANUFACTURER_1", "MANUFACTURER_2", "MANUFACTURER_3"],
                "lit_ref": ["", "Literature Ref 1", ""],
                "age": ["45", "62", "38"],
                "age_cod": ["YR", "YR", "YR"],
                "age_grp": ["A", "A", "A"],
                "sex": ["F", "M", "F"],
                "e_sub": ["Y", "N", "Y"],
                "wt": ["65", "80", "55"],
                "wt_cod": ["KG", "KG", "KG"],
                "rept_dt": ["20240115", "20240116", "20240117"],
                "to_mfr": ["Y", "N", "Y"],
                "occp_cod": ["MD", "PH", "RN"],
                "reporter_country": ["US", "CA", "GB"],
                "occr_country": ["US", "CA", "GB"],
            }
        )

        self.sample_drug = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST001", "TEST002", "TEST003"],
                "caseid": ["CASE001", "CASE001", "CASE002", "CASE003"],
                "drug_seq": ["1", "2", "1", "1"],
                "role_cod": ["PS", "C", "PS", "PS"],
                "drugname": ["HERCEPTIN", "DOXORUBICIN", "TRASTUZUMAB", "PACLITAXEL"],
                "prod_ai": ["TRASTUZUMAB", "DOXORUBICIN", "TRASTUZUMAB", "PACLITAXEL"],
                "val_vbm": ["1", "2", "1", "3"],
                "route": ["IV", "IV", "IV", "IV"],
                "dose_vbm": ["440 MG", "60 MG/M2", "6 MG/KG", "175 MG/M2"],
                "cum_dose_chr": ["2640", "360", "360", "1050"],
                "cum_dose_unit": ["MG", "MG", "MG", "MG"],
                "dechal": ["1", "2", "1", "N"],
                "rechal": ["N", "N", "N", "N"],
                "lot_num": ["LOT001", "", "LOT002", "LOT003"],
                "exp_dt": ["20251201", "20251115", "20251201", "20251030"],
                "nda_num": ["NDA12345", "NDA67890", "NDA12345", "NDA11111"],
                "dose_amt": ["440", "60", "6", "175"],
                "dose_unit": ["MG", "MG", "MG/KG", "MG/M2"],
                "dose_form": ["INJECTION", "INJECTION", "INJECTION", "INJECTION"],
                "dose_freq": ["Q3W", "Q3W", "Q3W", "Q3W"],
            }
        )

        self.sample_reac = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST001", "TEST002", "TEST003"],
                "caseid": ["CASE001", "CASE001", "CASE002", "CASE003"],
                "pt": [
                    "Cardiomyopathy",
                    "Ejection fraction decreased",
                    "Cardiac failure",
                    "Peripheral neuropathy",
                ],
                "drug_rec_act": [
                    "Drug withdrawn",
                    "Dose reduced",
                    "Drug withdrawn",
                    "Dose not changed",
                ],
            }
        )

        self.sample_outc = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST002"],
                "caseid": ["CASE001", "CASE002"],
                "outc_cod": ["HO", "RI"],
            }
        )

        self.sample_rpsr = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST002", "TEST003"],
                "caseid": ["CASE001", "CASE002", "CASE003"],
                "rpsr_cod": ["MD", "PH", "OT"],
            }
        )

        self.sample_ther = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST002"],
                "caseid": ["CASE001", "CASE002"],
                "dsg_drug_seq": ["1", "1"],
                "start_dt": ["20240101", "20240105"],
                "end_dt": ["20240315", "20240420"],
                "dur": ["74", "105"],
                "dur_cod": ["DY", "DY"],
            }
        )

        self.sample_indi = pd.DataFrame(
            {
                "primaryid": ["TEST001", "TEST002", "TEST003"],
                "caseid": ["CASE001", "CASE002", "CASE003"],
                "indi_drug_seq": ["1", "1", "1"],
                "indi_pt": ["Breast cancer", "Breast cancer", "Lung cancer"],
            }
        )

    def test_demo_file_validation(self):
        """Test DEMO file validation"""
        # Test valid data
        self.assertTrue(
            self.validator.validate_file_structure(self.sample_demo, "DEMO")
        )
        self.assertTrue(self.validator.validate_data_types(self.sample_demo, "DEMO"))
        self.assertTrue(self.validator.validate_data_quality(self.sample_demo, "DEMO"))

        # Test missing required columns
        invalid_demo = self.sample_demo.drop(columns=["primaryid"])
        self.validator.reset_validation_state()
        self.assertFalse(self.validator.validate_file_structure(invalid_demo, "DEMO"))

        # Test invalid date format
        invalid_demo = self.sample_demo.copy()
        invalid_demo.loc[0, "event_dt"] = "invalid_date"
        self.validator.reset_validation_state()
        self.validator.validate_data_types(invalid_demo, "DEMO")
        self.assertGreater(len(self.validator.validation_warnings), 0)

    def test_drug_file_validation(self):
        """Test DRUG file validation"""
        # Test valid data
        self.assertTrue(
            self.validator.validate_file_structure(self.sample_drug, "DRUG")
        )
        self.assertTrue(self.validator.validate_data_types(self.sample_drug, "DRUG"))
        self.assertTrue(self.validator.validate_data_quality(self.sample_drug, "DRUG"))

        # Test invalid role code
        invalid_drug = self.sample_drug.copy()
        invalid_drug.loc[0, "role_cod"] = "INVALID"
        self.validator.reset_validation_state()
        self.validator.validate_data_types(invalid_drug, "DRUG")
        self.assertGreater(len(self.validator.validation_warnings), 0)

    def test_reac_file_validation(self):
        """Test REAC file validation"""
        # Test valid data
        self.assertTrue(
            self.validator.validate_file_structure(self.sample_reac, "REAC")
        )
        self.assertTrue(self.validator.validate_data_types(self.sample_reac, "REAC"))
        self.assertTrue(self.validator.validate_data_quality(self.sample_reac, "REAC"))

        # Test empty adverse event terms
        invalid_reac = self.sample_reac.copy()
        invalid_reac.loc[0, "pt"] = None
        self.validator.reset_validation_state()
        self.validator.validate_data_quality(invalid_reac, "REAC")
        self.assertGreater(len(self.validator.validation_warnings), 0)

    def test_cross_file_validation(self):
        """Test cross-file consistency validation"""
        files_data = {
            "DEMO": self.sample_demo,
            "DRUG": self.sample_drug,
            "REAC": self.sample_reac,
            "OUTC": self.sample_outc,
        }

        self.assertTrue(self.validator.validate_cross_file_consistency(files_data))

        # Test inconsistent primary IDs
        inconsistent_reac = self.sample_reac.copy()
        inconsistent_reac.loc[0, "primaryid"] = "MISSING_ID"
        files_data["REAC"] = inconsistent_reac

        self.validator.reset_validation_state()
        self.validator.validate_cross_file_consistency(files_data)
        self.assertGreater(len(self.validator.validation_warnings), 0)

    def test_comprehensive_validation(self):
        """Test comprehensive validation of all files"""
        files_data = {
            "DEMO": self.sample_demo,
            "DRUG": self.sample_drug,
            "REAC": self.sample_reac,
            "OUTC": self.sample_outc,
            "RPSR": self.sample_rpsr,
            "THER": self.sample_ther,
            "INDI": self.sample_indi,
        }

        report = validate_faers_files(files_data)

        self.assertTrue(report["overall_valid"])
        self.assertEqual(report["total_errors"], 0)
        self.assertIn("file_reports", report)
        self.assertIn("cross_file_report", report)
        self.assertIn("recommendations", report)

        # Check that all file types are validated
        expected_files = {"DEMO", "DRUG", "REAC", "OUTC", "RPSR", "THER", "INDI"}
        self.assertEqual(set(report["file_reports"].keys()), expected_files)

    def test_schema_column_definitions(self):
        """Test that schema definitions match expected FAERS structure"""
        # Test that all expected columns are defined in validation rules
        for file_type, rules in self.validator.VALIDATION_RULES.items():
            self.assertIn("required_columns", rules)
            self.assertIsInstance(rules["required_columns"], list)

            # Check that required columns exist in sample data
            if file_type == "DEMO":
                sample_data = self.sample_demo
            elif file_type == "DRUG":
                sample_data = self.sample_drug
            elif file_type == "REAC":
                sample_data = self.sample_reac
            elif file_type == "OUTC":
                sample_data = self.sample_outc
            elif file_type == "RPSR":
                sample_data = self.sample_rpsr
            elif file_type == "THER":
                sample_data = self.sample_ther
            elif file_type == "INDI":
                sample_data = self.sample_indi
            else:
                continue

            for required_col in rules["required_columns"]:
                self.assertIn(
                    required_col,
                    sample_data.columns,
                    f"Required column {required_col} missing from {file_type} sample data",
                )


class TestFAERSDataTypes(unittest.TestCase):
    """Test FAERS data type handling and conversion"""

    def test_date_validation(self):
        """Test date format validation"""
        validator = FAERSDataValidator()

        # Valid dates
        valid_dates = pd.Series(["20240115", "20240201", "202401"])
        invalid_count = validator._validate_date_column(valid_dates, "test_date")
        self.assertEqual(invalid_count, 0)

        # Invalid dates
        invalid_dates = pd.Series(
            ["2024-01-15", "invalid", "20241301"]
        )  # Wrong format, invalid, invalid month
        invalid_count = validator._validate_date_column(invalid_dates, "test_date")
        self.assertGreater(invalid_count, 0)

    def test_numeric_validation(self):
        """Test numeric value validation"""
        validator = FAERSDataValidator()

        # Valid numbers
        valid_numbers = pd.Series(["45", "62.5", "0", "100"])
        invalid_count = validator._validate_numeric_column(
            valid_numbers, "test_numeric"
        )
        self.assertEqual(invalid_count, 0)

        # Invalid numbers
        invalid_numbers = pd.Series(["not_a_number", "abc", ""])
        invalid_count = validator._validate_numeric_column(
            invalid_numbers, "test_numeric"
        )
        self.assertGreater(invalid_count, 0)

    def test_code_validation(self):
        """Test code value validation"""
        validator = FAERSDataValidator()

        # Valid codes
        valid_codes = pd.Series(["PS", "SS", "C"])
        valid_code_list = ["PS", "SS", "C", "I"]
        invalid_count = validator._validate_code_column(
            valid_codes, "test_code", valid_code_list
        )
        self.assertEqual(invalid_count, 0)

        # Invalid codes
        invalid_codes = pd.Series(["PS", "INVALID", "XYZ"])
        invalid_count = validator._validate_code_column(
            invalid_codes, "test_code", valid_code_list
        )
        self.assertEqual(invalid_count, 2)  # 'INVALID' and 'XYZ' are invalid


def run_schema_tests():
    """Run all FAERS schema tests"""
    print("Running FAERS Schema Tests...")
    print("=" * 50)

    # Create test suite
    test_suite = unittest.TestSuite()

    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestFAERSSchema))
    test_suite.addTest(unittest.makeSuite(TestFAERSDataTypes))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)

    # Print summary
    print("\n" + "=" * 50)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")

    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")

    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")

    success = len(result.failures) == 0 and len(result.errors) == 0
    print(f"\nOverall result: {'PASS' if success else 'FAIL'}")

    return success


if __name__ == "__main__":
    success = run_schema_tests()
    sys.exit(0 if success else 1)
