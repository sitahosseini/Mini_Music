import sys
import os
import shutil
import json
import flet as ft
import flet_audio as fta

from app.services.music_service import scan_music_folder


# -------------------- SETTINGS --------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXE_DIR = os.path.dirname(sys.executable)
APP_DIR = EXE_DIR if getattr(sys, "frozen", False) else BASE_DIR

MUSIC_CANDIDATES = [
    os.path.join(EXE_DIR, "app", "assets", "music"),
    os.path.join(BASE_DIR, "assets", "music"),
    os.path.join(os.getcwd(), "assets", "music"),
]
MUSIC_FOLDER = next(
    (path for path in MUSIC_CANDIDATES if os.path.isdir(path)),
    MUSIC_CANDIDATES[0],
)

USER_MUSIC_FOLDER = os.path.join(APP_DIR, "music")
os.makedirs(USER_MUSIC_FOLDER, exist_ok=True)
FAVORITES_FILE = os.path.join(APP_DIR, "favorites.json")

BG = "#121212"
SIDEBAR = "#080808"
PANEL = "#181818"
CARD = "#202020"
GREEN = "#1D70B9"
MUTED = "#AAAAAA"


def duration_to_seconds(value):
    if value is None:
        return 0
    if hasattr(value, "in_seconds"):
        return max(0, int(value.in_seconds))
    if hasattr(value, "in_milliseconds"):
        return max(0, int(value.in_milliseconds / 1000))
    if hasattr(value, "total_seconds"):
        return max(0, int(value.total_seconds()))
    return max(0, int(value))


def to_seconds(value):
    if value is None:
        return 0.0
    if hasattr(value, "in_milliseconds"):
        return max(0.0, float(value.in_milliseconds) / 1000)
    if hasattr(value, "in_seconds"):
        return max(0.0, float(value.in_seconds))
    if hasattr(value, "total_seconds"):
        return max(0.0, float(value.total_seconds()))
    try:
        return max(0.0, float(value) / 1000)
    except (TypeError, ValueError):
        return 0.0


def format_time(seconds):
    seconds = duration_to_seconds(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


# -------------------- MAIN APP --------------------

def main(page: ft.Page):
    page.title = "Mini Music"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG
    page.padding = 0
    page.window.width = 1100
    page.window.height = 750
    page.window.min_width = 850
    page.window.min_height = 600

    os.makedirs(MUSIC_FOLDER, exist_ok=True)

    # -------------------- MUSIC LIST --------------------

    songs = []

    def refresh_songs():
        songs.clear()
        for folder in [MUSIC_FOLDER, USER_MUSIC_FOLDER]:
            for song in scan_music_folder(folder):
                if folder == MUSIC_FOLDER:
                    song["file"] = "music/" + os.path.basename(song["file"])
                songs.append(song)

    refresh_songs()

    # Load favorite songs saved from previous sessions.
    try:
        with open(FAVORITES_FILE, "r", encoding="utf-8") as file:
            favorites = set(json.load(file))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        favorites = set()

    current_view = "library"
    search_query = ""

    current_index = -1
    playing = False
    duration_seconds = 0
    changing_song = False

    # -------------------- PLAYER UI --------------------

    song_title = ft.Text("Select a song", size=14, weight=ft.FontWeight.BOLD, max_lines=1)
    song_artist = ft.Text("Mini Music", size=11, color=MUTED, max_lines=1)
    current_time = ft.Text("0:00", size=10, color=MUTED)
    total_time = ft.Text("0:00", size=10, color=MUTED)

    progress_slider = ft.Slider(
        min=0, max=1, value=0,
        active_color=GREEN, inactive_color="#444444", expand=True,
    )
    volume_slider = ft.Slider(
        min=0, max=1, value=0.7,
        active_color=GREEN, width=115,
    )
    play_button = ft.IconButton(
        icon=ft.Icons.PLAY_CIRCLE, icon_size=43, icon_color=GREEN,
    )

    content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=14)

    def show_message(message):
        page.snack_bar = ft.SnackBar(content=ft.Text(message))
        page.snack_bar.open = True
        page.update()

    # -------------------- AUDIO EVENTS --------------------

    async def on_position_change(e):
        if changing_song:
            return

        seconds = min(to_seconds(e.position), duration_seconds) if duration_seconds else to_seconds(e.position)
        if duration_seconds > 0:
            progress_slider.max = duration_seconds
            progress_slider.value = seconds

        current_time.value = format_time(seconds)
        page.update()

    async def on_duration_change(e):
        nonlocal duration_seconds
        seconds = to_seconds(getattr(e, "duration", 0))
        if seconds > 0:
            duration_seconds = seconds
            progress_slider.max = max(duration_seconds, 1)
            total_time.value = format_time(duration_seconds)
            page.update()

    async def on_state_change(e):
        state = str(getattr(e, "state", "")).lower()
        if "completed" in state and not changing_song and playing:
            await next_song(None)

    # -------------------- AUDIO PLAYER --------------------

    audio = None

    def ensure_audio():
        nonlocal audio
        if audio is None:
            audio = fta.Audio(
                src=songs[0]["file"],
                autoplay=False,
                volume=volume_slider.value,
                on_position_change=on_position_change,
                on_duration_change=on_duration_change,
                on_state_change=on_state_change,
            )
            page.services.append(audio)
        return audio

    if songs:
        ensure_audio()

    # -------------------- PLAYBACK CONTROLS --------------------

    async def play_song(index):
        nonlocal current_index, playing, duration_seconds, changing_song

        if not songs:
            show_message("Your music library is empty. Add music first.")
            return
        if not 0 <= index < len(songs):
            return

        player = ensure_audio()
        changing_song = True
        playing = False

        try:
            await player.release()

            current_index = index
            selected = songs[index]
            duration_seconds = duration_to_seconds(selected.get("duration", 0))

            player.src = selected["file"]
            player.volume = volume_slider.value

            song_title.value = selected["title"]
            song_artist.value = selected["artist"]
            current_time.value = "0:00"
            total_time.value = format_time(duration_seconds)
            progress_slider.max = max(duration_seconds, 1)
            progress_slider.value = 0
            play_button.icon = ft.Icons.PAUSE_CIRCLE

            page.update()
            await player.play()
            playing = True

        except Exception as error:
            playing = False
            play_button.icon = ft.Icons.PLAY_CIRCLE
            show_message(f"Could not play this song: {error}")

        finally:
            changing_song = False
            page.update()

    async def toggle_play(e):
        nonlocal playing

        if not songs:
            show_message("Your music library is empty.")
            return

        player = ensure_audio()
        try:
            if current_index == -1:
                await play_song(0)
            elif playing:
                await player.pause()
                playing = False
                play_button.icon = ft.Icons.PLAY_CIRCLE
            else:
                await player.resume()
                playing = True
                play_button.icon = ft.Icons.PAUSE_CIRCLE
            page.update()
        except Exception as error:
            show_message(f"Player error: {error}")

    async def next_song(e):
        if songs:
            index = 0 if current_index == -1 else (current_index + 1) % len(songs)
            await play_song(index)

    async def previous_song(e):
        if songs:
            index = 0 if current_index == -1 else (current_index - 1) % len(songs)
            await play_song(index)

    async def seek_song(e):
        if audio is not None and current_index != -1:
            try:
                await audio.seek(ft.Duration(seconds=int(e.control.value)))
            except Exception as error:
                show_message(f"Could not seek: {error}")

    async def change_volume(e):
        if audio is not None:
            audio.volume = e.control.value
            audio.update()

    progress_slider.on_change = seek_song
    volume_slider.on_change = change_volume
    play_button.on_click = toggle_play

    # -------------------- FAVORITES AND SONG FILES --------------------

    def save_favorites():
        with open(FAVORITES_FILE, "w", encoding="utf-8") as file:
            json.dump(sorted(favorites), file, ensure_ascii=False, indent=2)

    def is_user_song(song):
        song_path = os.path.abspath(song["file"])
        user_folder = os.path.abspath(USER_MUSIC_FOLDER)
        try:
            return os.path.commonpath([song_path, user_folder]) == user_folder
        except ValueError:
            return False

    def toggle_favorite(song):
        song_path = song["file"]
        if song_path in favorites:
            favorites.remove(song_path)
        else:
            favorites.add(song_path)

        save_favorites()

        if current_view == "favorites":
            show_favorites()
        else:
            library(search_query)

    async def delete_song(e, song):
        nonlocal current_index, playing, duration_seconds, changing_song

        if not is_user_song(song):
            return

        is_current_song = (
            0 <= current_index < len(songs)
            and songs[current_index]["file"] == song["file"]
        )

        if is_current_song:
            changing_song = True
            try:
                if audio is not None:
                    await audio.release()
            except Exception:
                pass
            finally:
                changing_song = False

            current_index = -1
            playing = False
            duration_seconds = 0
            song_title.value = "Select a song"
            song_artist.value = "Mini Music"
            current_time.value = "0:00"
            total_time.value = "0:00"
            progress_slider.max = 1
            progress_slider.value = 0
            play_button.icon = ft.Icons.PLAY_CIRCLE

        try:
            os.remove(song["file"])
        except OSError as error:
            show_message(f"Could not delete this song: {error}")
            return

        favorites.discard(song["file"])
        save_favorites()
        refresh_library(notify=False)
        show_message("Song deleted from Mini Music.")

    # -------------------- SONG CARDS --------------------

    def song_card(song, index):
        return ft.Container(
            bgcolor="#26352B" if index == current_index else CARD,
            border_radius=12,
            padding=12,
            content=ft.Row(
                [
                    ft.Container(
                        bgcolor="#303030", padding=10, border_radius=9,
                        content=ft.Icon(ft.Icons.ALBUM, color=GREEN, size=28),
                    ),
                    ft.Column(
                        [
                            ft.Text(song["title"], weight=ft.FontWeight.BOLD, max_lines=1),
                            ft.Text(song["artist"], color=MUTED, size=11, max_lines=1),
                        ],
                        expand=True, spacing=4,
                    ),
                    ft.Text(format_time(song.get("duration", 0)), color=MUTED, size=11),
                    ft.IconButton(
                        icon=ft.Icons.FAVORITE if song["file"] in favorites else ft.Icons.FAVORITE_BORDER,
                        icon_color="#E91E63" if song["file"] in favorites else MUTED,
                        tooltip="Remove from favorites" if song["file"] in favorites else "Add to favorites",
                        on_click=lambda e, selected=song: toggle_favorite(selected),
                    ),
                    *(
                        [ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_color=MUTED,
                            tooltip="Delete song",
                            on_click=lambda e, selected=song: delete_song(e, selected),
                        )]
                        if is_user_song(song) else []
                    ),
                    ft.IconButton(
                        icon=ft.Icons.PLAY_CIRCLE, icon_color=GREEN,
                        tooltip="Play", on_click=lambda e, i=index: play_song(i),
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def empty_message():
        return ft.Container(
            padding=30,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.MUSIC_OFF, size=52, color="#777777"),
                    ft.Text("Your music library is empty.", size=16, color=MUTED),
                    ft.Text("Add MP3, WAV, OGG or FLAC files.", color="#777777"),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
        )

    # -------------------- MUSIC LIBRARY PAGE --------------------

    def library(query=None):
        nonlocal current_view, search_query
        current_view = "library"
        if query is not None:
            search_query = query

        search_box = ft.TextField(
            hint_text="Search songs or artists...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=CARD,
            border_radius=12,
            value=search_query,
        )
        results = ft.Column(spacing=10)

        def search_changed(e=None):
            nonlocal search_query
            search_query = (search_box.value or "").strip()
            query_text = search_query.lower()
            matches = [
                (song, i) for i, song in enumerate(songs)
                if query_text in song["title"].lower()
                or query_text in song["artist"].lower()
            ]

            results.controls = [song_card(song, i) for song, i in matches]
            if not matches:
                if not songs and not query_text:
                    results.controls = [empty_message()]
                else:
                    results.controls = [ft.Text("No songs found.", color=MUTED)]

            count_text.value = f"{len(matches)} songs"
            page.update()

        count_text = ft.Text("", color=MUTED)
        search_box.on_change = search_changed

        content.controls = [
            ft.Row(
                [
                    ft.Text("Music Library", size=28, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True),
                    ft.IconButton(
                        icon=ft.Icons.REFRESH,
                        tooltip="Refresh songs",
                        on_click=refresh_library,
                    ),
                ]
            ),
            search_box,
            ft.Text("Your music collection", color=MUTED),
            count_text,
            results,
        ]

        search_changed()
        page.update()

    def refresh_library(e=None, notify=True):
        nonlocal current_index

        old_path = songs[current_index]["file"] if 0 <= current_index < len(songs) else None
        refresh_songs()
        current_index = next(
            (i for i, song in enumerate(songs) if song["file"] == old_path),
            -1,
        )

        if current_index == -1 and old_path:
            song_title.value = "Select a song"
            song_artist.value = "Mini Music"
            play_button.icon = ft.Icons.PLAY_CIRCLE

        if current_view == "favorites":
            show_favorites()
        else:
            library(search_query)

        if notify:
            show_message("Music list updated.")

    # -------------------- FAVORITES PAGE --------------------

    def show_favorites():
        nonlocal current_view
        current_view = "favorites"

        favorite_songs = [
            (song, i) for i, song in enumerate(songs)
            if song["file"] in favorites
        ]

        content.controls = [
            ft.Text("Favorite Songs", size=28, weight=ft.FontWeight.BOLD),
            ft.Text(f"{len(favorite_songs)} favorite songs", color=MUTED),
        ]

        if favorite_songs:
            content.controls.extend(
                song_card(song, i) for song, i in favorite_songs
            )
        else:
            content.controls.append(
                ft.Text("You have no favorite songs yet.", color=MUTED)
            )

        page.update()

    # -------------------- ADD MUSIC FROM COMPUTER --------------------

    file_picker = ft.FilePicker()
    page.services.append(file_picker)

    async def add_music_files(e):
        selected_files = await file_picker.pick_files(
            dialog_title="Select music files",
            file_type=ft.FilePickerFileType.CUSTOM,
            allow_multiple=True,
            allowed_extensions=["mp3", "wav", "ogg", "flac"],
        )
        if not selected_files:
            return

        copied = 0
        for selected_file in selected_files:
            if not selected_file.path:
                continue

            filename = os.path.basename(selected_file.path)
            destination = os.path.join(USER_MUSIC_FOLDER, filename)

            if not os.path.exists(destination):
                shutil.copy2(selected_file.path, destination)
                copied += 1

        refresh_library(notify=False)
        show_message(f"{copied} new songs added.")

    # -------------------- SIDEBAR --------------------

    sidebar = ft.Container(
        width=210,
        bgcolor=SIDEBAR,
        padding=18,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MUSIC_NOTE, color=GREEN, size=28),
                        ft.Text("Mini Music", size=23, weight=ft.FontWeight.BOLD),
                    ]
                ),
                ft.Container(height=25),
                ft.TextButton("Music Library", icon=ft.Icons.MUSIC_NOTE, on_click=lambda e: library()),
                ft.TextButton("Favorite Songs", icon=ft.Icons.FAVORITE, on_click=lambda e: show_favorites()),
                ft.Container(expand=True),
                ft.Button(
                    "Add Music",
                    icon=ft.Icons.ADD,
                    on_click=add_music_files,
                ),
            ],
            spacing=12,
        ),
    )

    # -------------------- PLAYER BAR --------------------

    player_bar = ft.Container(
        bgcolor=PANEL,
        padding=12,
        content=ft.Column(
            [
                ft.Row([current_time, progress_slider, total_time], spacing=8),
                ft.Row(
                    [
                        ft.Column([song_title, song_artist], expand=True, spacing=3),
                        ft.IconButton(
                            icon=ft.Icons.SKIP_PREVIOUS,
                            tooltip="Previous",
                            on_click=previous_song,
                        ),
                        play_button,
                        ft.IconButton(
                            icon=ft.Icons.SKIP_NEXT,
                            tooltip="Next",
                            on_click=next_song,
                        ),
                        ft.Icon(ft.Icons.VOLUME_UP, color=MUTED),
                        volume_slider,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=4,
        ),
    )

    # -------------------- MAIN LAYOUT --------------------

    page.add(
        ft.Column(
            [
                ft.Row([sidebar, content], expand=True, spacing=0),
                player_bar,
            ],
            expand=True,
            spacing=0,
        )
    )
    library()


ft.run(main, assets_dir="assets")
