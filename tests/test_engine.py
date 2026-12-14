import unittest
from datetime import datetime, timedelta, timezone

import engine


class TokenizeTests(unittest.TestCase):
    def test_drops_stopwords_and_short_tokens(self):
        self.assertEqual(engine.tokenize("AI music generation tool"), {"music"})

    def test_keeps_technical_tokens(self):
        self.assertIn("midi", engine.tokenize("audio to MIDI transcription"))


class CategoryTests(unittest.TestCase):
    def test_audio_to_midi_wins(self):
        self.assertEqual(engine.category_for("polyphonic audio to midi transcription"), "Audio→MIDI·채보")

    def test_music_generation(self):
        self.assertEqual(engine.category_for("text to music generation model"), "작곡·음악 생성")

    def test_unknown_falls_back(self):
        self.assertEqual(engine.category_for("a plain utility"), "기타 AI")


class ScoreTests(unittest.TestCase):
    def _item(self, **over):
        now = datetime.now(timezone.utc)
        item = {
            "name": "midi-transcriber",
            "description": "audio to midi transcription for music production",
            "topics": ["midi", "transcription"],
            "stargazers_count": 5000,
            "pushed_at": now.isoformat().replace("+00:00", "Z"),
            "created_at": (now - timedelta(days=30)).isoformat().replace("+00:00", "Z"),
        }
        item.update(over)
        return item

    def test_relevant_recent_repo_scores_high(self):
        score, interest, context, why = engine.score_repo(
            self._item(), {"interests": ["MIDI transcription"], "language": "en"}, "midi transcription logic"
        )
        self.assertGreaterEqual(score, 70)
        self.assertGreater(interest, 0)
        self.assertGreater(context, 0)
        self.assertTrue(why)

    def test_stale_unknown_repo_scores_low(self):
        old = (datetime.now(timezone.utc) - timedelta(days=900)).isoformat().replace("+00:00", "Z")
        score, *_ = engine.score_repo(
            self._item(stargazers_count=0, pushed_at=old, created_at=old, description="plain utility", topics=[]),
            {"interests": [], "language": "en"},
            "",
        )
        self.assertLessEqual(score, 5)

    def test_parse_dt_handles_garbage(self):
        self.assertEqual(engine.parse_dt("not-a-date").year, 2000)


if __name__ == "__main__":
    unittest.main()
