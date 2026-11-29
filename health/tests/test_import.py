import io
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from health.models import HealthRecord

from .helpers import PLAIN_STATIC, BaseTest

HEADER = "Date,Food,Exercise,Water,Sleep,Weight,Height\n"


@PLAIN_STATIC
class ImportTests(BaseTest):
    def upload(self, name, content, ctype="text/csv"):
        self.login()
        f = SimpleUploadedFile(name, content.encode() if isinstance(content, str) else content, content_type=ctype)
        return self.client.post(reverse("health:input"), {"action": "import_file", "file": f}, follow=True)

    def messages(self, response):
        return " ".join(str(m) for m in response.context["messages"])

    def test_good_csv_is_imported_for_this_user_only(self):
        response = self.upload("ok.csv", HEADER + "2025-01-01,2000,30,2000,7,70,170\n2025-01-02,2100,40,2500,8,70,170\n")
        self.assertIn("Imported 2 records", self.messages(response))
        self.assertEqual(HealthRecord.objects.filter(user=self.alice).count(), 2)
        self.assertEqual(HealthRecord.objects.filter(user=self.bob).count(), 0)

    def test_xlsx_is_imported(self):
        import pandas as pd
        buffer = io.BytesIO()
        pd.DataFrame([{"Date": "2025-01-01", "Food": 2000, "Exercise": 30, "Water": 2000, "Sleep": 7,
                       "Weight": 70, "Height": 170}]).to_excel(buffer, index=False)
        response = self.upload("ok.xlsx", buffer.getvalue(), "application/octet-stream")
        self.assertIn("Imported 1 records", self.messages(response))

    def test_height_zero_is_rejected_with_row_number(self):
        response = self.upload("zero.csv", HEADER + "2025-01-01,2000,30,2000,7,70,170\n2025-01-02,2000,30,2000,7,70,0\n")
        self.assertIn("Row 3: Height must be between", self.messages(response))
        self.assertEqual(HealthRecord.objects.count(), 0, "nothing is saved if one row is bad")

    def test_impossible_values_rejected(self):
        response = self.upload("bad.csv", HEADER + "2025-01-01,-50,30,2000,40,70,170\n")
        self.assertIn("Food must be between", self.messages(response))

    def test_bad_date_rejected(self):
        response = self.upload("bad.csv", HEADER + "<script>1</script>,2000,30,2000,7,70,170\n")
        text = self.messages(response)
        self.assertIn("date is not valid", text)
        self.assertNotIn("<script>", response.content.decode())

    def test_missing_columns(self):
        response = self.upload("cols.csv", "Date,Food\n2025-01-01,2000\n")
        self.assertIn("Missing columns: Exercise", self.messages(response))

    def test_wrong_extension(self):
        response = self.upload("evil.html", "<script>alert(1)</script>", "text/html")
        self.assertIn("Only .csv and .xlsx", self.messages(response))

    def test_fake_xlsx(self):
        response = self.upload("fake.xlsx", b"PK\x03\x04garbage" * 20, "application/octet-stream")
        text = self.messages(response)
        self.assertIn("not a valid Excel", text)
        self.assertNotIn("BadZipFile", response.content.decode())

    def test_zip_that_is_not_excel(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("hello.txt", "hi")
        response = self.upload("zip.xlsx", buffer.getvalue(), "application/octet-stream")
        self.assertIn("could not be read", self.messages(response))

    @override_settings(IMPORT_MAX_BYTES=1000)
    def test_too_large(self):
        response = self.upload("big.csv", HEADER + "2025-01-01,2000,30,2000,7,70,170\n" * 50)
        self.assertIn("too large", self.messages(response))

    @override_settings(IMPORT_MAX_ROWS=10)
    def test_too_many_rows(self):
        response = self.upload("many.csv", HEADER + "2025-01-01,2000,30,2000,7,70,170\n" * 11)
        self.assertIn("Too many rows", self.messages(response))

    def test_reimport_updates_instead_of_duplicating(self):
        self.upload("a.csv", HEADER + "2025-01-01,2000,30,2000,7,70,170\n")
        self.upload("b.csv", HEADER + "2025-01-01,2500,30,2000,7,70,170\n")
        self.assertEqual(HealthRecord.objects.get(user=self.alice).food, 2500)
