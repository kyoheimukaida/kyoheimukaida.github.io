import unittest

from scripts.update_grants import merge_records, normalize_grant


def grant(number, *, source="KAKEN", public=True, **fields):
    return normalize_grant({
        "grant_number": number, "title_ja": "研究課題",
        "source": source, "public": public, **fields,
    })


class GrantRefreshTests(unittest.TestCase):
    def setUp(self):
        self.saved = [grant(f"26K{i:05d}") for i in range(4)]

    def by_number(self, records):
        return {record["grant_number"]: record for record in records}

    def test_successful_empty_refresh_preserves_all_known_grants(self):
        self.assertEqual(
            self.by_number(merge_records([], [], self.saved, True)),
            self.by_number(self.saved),
        )

    def test_partial_refresh_updates_and_adds_without_deleting(self):
        updated = grant("26K00000", title_en="Updated title")
        added = grant("26K00004")
        records = merge_records([updated, added], [], self.saved, True)
        self.assertEqual(len(records), 5)
        by_number = self.by_number(records)
        self.assertEqual(set(by_number), {*self.by_number(self.saved), "26K00004"})
        self.assertEqual(by_number["26K00000"]["title_en"], "Updated title")

    def test_failed_refresh_uses_cache_and_current_manual_only(self):
        stale = grant("manual-old", source="manual")
        current = grant("manual-current", source="manual")
        ignored = grant("26K00009")
        records = merge_records([ignored], [current], self.saved + [stale], False)
        self.assertEqual(set(self.by_number(records)), {*self.by_number(self.saved), "manual-current"})

    def test_manual_override_preserves_kaken_provenance(self):
        manual = grant("26K00000", source="manual", notes_public="Public note")
        records = merge_records([], [manual], self.saved, True)
        updated = self.by_number(records)["26K00000"]
        self.assertEqual(updated["notes_public"], "Public note")
        self.assertEqual(updated["source"], "KAKEN")
        self.assertEqual(merge_records([], [manual], records, True), records)

    def test_nonpublic_inputs_are_not_published(self):
        private = grant("26K00009", public=False)
        self.assertEqual(merge_records([private], [private], [private], True), [])


if __name__ == "__main__":
    unittest.main()
