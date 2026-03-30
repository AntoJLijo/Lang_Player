# subtitle_manager.py
class SubtitleManager:
    """Handles loading and querying of SRT subtitle files."""
    def __init__(self):
        self.subtitles = []   # list of (start_ms, end_ms, text)

    def load_file(self, file_path):
        """Load subtitles from an SRT file. Returns True on success."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.subtitles = self._parse_srt(content)
            print(f"[SubtitleManager] Loaded {len(self.subtitles)} entries from {file_path}")
            return True
        except Exception as e:
            print(f"[SubtitleManager] Error loading {file_path}: {e}")
            return False

    def _parse_srt(self, content):
        """Parse SRT content and return list of (start_ms, end_ms, text)."""
        subtitles = []
        blocks = content.strip().split('\n\n')
        for block in blocks:
            lines = block.split('\n')
            if len(lines) >= 3:
                time_line = lines[1]
                text = '\n'.join(lines[2:])
                if ' --> ' in time_line:
                    start_str, end_str = time_line.split(' --> ')
                    start_ms = self._time_to_ms(start_str)
                    end_ms = self._time_to_ms(end_str)
                    subtitles.append((start_ms, end_ms, text))
        return subtitles

    def _time_to_ms(self, time_str):
        """Convert SRT time string (HH:MM:SS,mmm) to milliseconds."""
        time_str = time_str.replace(',', '.')
        parts = time_str.split(':')
        if len(parts) == 3:
            h, m, s = parts
            sec, ms = s.split('.')
            return int(h) * 3600000 + int(m) * 60000 + int(sec) * 1000 + int(ms)
        return 0

    def get_active_subtitle(self, time_ms):
        """Return subtitle text active at the given time (ms), or empty string."""
        for start, end, text in self.subtitles:
            if start <= time_ms <= end:
                return text
        return ""

    def get_subtitle_count(self):
        return len(self.subtitles)