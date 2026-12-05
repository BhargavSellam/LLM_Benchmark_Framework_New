import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from benchmark.services.data_file_service import DatasetUploadError, build_data_analysis_prompt, parse_uploaded_dataset
from benchmark.utils.task_classifier import classify_prompt_detailed


class DataFileServiceTests(SimpleTestCase):
    def test_csv_upload_is_parsed(self):
        upload = SimpleUploadedFile("sales.csv", b"region,sales\nNorth,100\nSouth,250\n", content_type="text/csv")
        dataset = parse_uploaded_dataset(upload)
        self.assertEqual(dataset.rows, 2)
        self.assertEqual(dataset.columns, 2)
        self.assertEqual(dataset.column_names, ["region", "sales"])

    def test_dataset_forces_data_analysis_route(self):
        result = classify_prompt_detailed("Which region performed best?", has_dataset=True)
        self.assertTrue(result.supported)
        self.assertEqual(result.domain, "data")

    def test_grounded_prompt_contains_question_and_data(self):
        upload = SimpleUploadedFile("sales.csv", b"region,sales\nNorth,100\nSouth,250\n")
        dataset = parse_uploaded_dataset(upload)
        prompt = build_data_analysis_prompt("Which region is highest?", dataset)
        self.assertIn("Which region is highest?", prompt)
        self.assertIn("South", prompt)
        self.assertIn("250", prompt)

    def test_unsupported_extension_is_rejected(self):
        upload = SimpleUploadedFile("notes.exe", b"not data")
        with self.assertRaises(DatasetUploadError):
            parse_uploaded_dataset(upload)
