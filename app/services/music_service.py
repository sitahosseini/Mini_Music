import os
from mutagen import File


def scan_music_folder(folder):
    songs = []

    if not os.path.exists(folder):
        return songs

    for filename in os.listdir(folder):
        if not filename.lower().endswith((".mp3", ".wav", ".ogg", ".flac")):
            continue

        file_path = os.path.join(folder, filename)

        try:
            audio = File(file_path)

            if audio is None:
                continue

            title = os.path.splitext(filename)[0]
            artist = "Unknown Artist"
            duration = audio.info.length

            if audio.tags:
                title = str(
                    audio.tags.get("TIT2")
                    or audio.tags.get("title")
                    or title
                )

                artist = str(
                    audio.tags.get("TPE1")
                    or audio.tags.get("artist")
                    or artist
                )

            songs.append({
                "title": title,
                "artist": artist,
                "duration": duration,
                "file": file_path
            })

        except Exception as error:
            print(f"Error reading {filename}: {error}")

    return songs