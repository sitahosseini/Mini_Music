import os
import flet as ft
import flet_audio as fta


def main(page: ft.Page):
    page.title = "Mini Music"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#121212"
    page.padding = 0
    page.window.width = 1100
    page.window.height = 750

    music_folder = "assets/music"

    songs = [
        {
            "title": os.path.splitext(file)[0],
            "artist": "Unknown Artist",
            "file": "music/" + file
        }
        for file in os.listdir(music_folder)
        if file.lower().endswith(".mp3")
    ]

    current_index = 0
    playing = False
    started = False

    audio = fta.Audio(src=songs[0]["file"], autoplay=False)
    page.services.append(audio)

    title = ft.Text("Select a song", weight="bold", size=14)
    artist = ft.Text("Mini Music", color="#AAAAAA", size=11)

    play_button = ft.IconButton(
        icon=ft.Icons.PLAY_CIRCLE,
        icon_size=42,
        icon_color="#1DB954"
    )

    content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)

    # PLAY SONG

    async def play_song(i):
        nonlocal current_index, playing, started

        current_index = i
        audio.src = songs[i]["file"]

        await audio.play()

        title.value = songs[i]["title"]
        artist.value = songs[i]["artist"]

        playing = True
        started = True
        play_button.icon = ft.Icons.PAUSE_CIRCLE

        page.update()

    # PLAY / PAUSE

    async def toggle_play(e):
        nonlocal playing, started

        if playing:
            await audio.pause()
            playing = False
            play_button.icon = ft.Icons.PLAY_CIRCLE

        else:
            if started:
                await audio.resume()
            else:
                await audio.play()
                started = True

            playing = True
            play_button.icon = ft.Icons.PAUSE_CIRCLE

        page.update()

    # NEXT / PREVIOUS

    async def next_song(e):
        await play_song((current_index + 1) % len(songs))

    async def previous_song(e):
        await play_song((current_index - 1) % len(songs))

    play_button.on_click = toggle_play

    # SONG CARD

    def song_card(song, i):
        return ft.Container(
            bgcolor="#202020",
            padding=12,
            border_radius=12,
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(
                            ft.Icons.ALBUM,
                            color="#1DB954",
                            size=30
                        ),
                        bgcolor="#303030",
                        padding=10,
                        border_radius=8
                    ),
                    ft.Column(
                        [
                            ft.Text(song["title"], weight="bold"),
                            ft.Text(
                                song["artist"],
                                color="#AAAAAA",
                                size=11
                            )
                        ],
                        expand=True,
                        spacing=4
                    ),
                    ft.IconButton(
                        icon=ft.Icons.PLAY_CIRCLE,
                        icon_color="#1DB954",
                        on_click=lambda e, i=i: play_song(i)
                    )
                ]
            )
        )

    # HOME

    def home():
        content.controls = [
            ft.Text("Good afternoon 👋", size=28, weight="bold"),
            ft.Text(
                "Discover your favorite music",
                color="#AAAAAA"
            ),
            ft.Container(
                bgcolor="#1C3927",
                padding=22,
                border_radius=15,
                content=ft.Column(
                    [
                        ft.Text("YOUR MUSIC. YOUR WORLD.", color="#B8E5C5", size=11),
                        ft.Text(
                            "Music for every moment.",
                            size=23,
                            weight="bold"
                        ),
                        ft.Text(
                            "Enjoy your favorite songs.",
                            color="#CCCCCC"
                        )
                    ],
                    spacing=8
                )
            ),
            ft.Text("Recently Played", size=21, weight="bold"),
            *[
                song_card(song, i)
                for i, song in enumerate(songs)
            ]
        ]
        page.update()

    # LIBRARY

    def library():
        content.controls = [
            ft.Text("Your Library", size=28, weight="bold"),
            ft.Text("All your favorite songs in one place.", color="#AAAAAA"),
            ft.Container(height=10),
            *[
                song_card(song, i)
                for i, song in enumerate(songs)
            ]
        ]
        page.update()

    # SEARCH

    def search():
        search_box = ft.TextField(
            hint_text="Search songs or artists...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor="#202020",
            border_radius=12
        )

        results = ft.Column(spacing=10)

        def search_changed(e):
            q = search_box.value.lower().strip()

            filtered = [
                (song, i)
                for i, song in enumerate(songs)
                if q in song["title"].lower()
                or q in song["artist"].lower()
            ]

            results.controls = [
                song_card(song, i)
                for song, i in filtered
            ]

            if not filtered:
                results.controls = [
                    ft.Text("No songs found.", color="#AAAAAA")
                ]

            page.update()

        search_box.on_change = search_changed

        content.controls = [
            ft.Text("Search", size=28, weight="bold"),
            search_box,
            ft.Text("Your Results", size=20, weight="bold"),
            results
        ]
        page.update()

    # SIDEBAR

    sidebar = ft.Container(
        width=210,
        bgcolor="#080808",
        padding=18,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MUSIC_NOTE, color="#1DB954", size=28),
                        ft.Text("Mini Music", size=23, weight="bold")
                    ]
                ),
                ft.Container(height=25),
                ft.TextButton(
                    "Home",
                    icon=ft.Icons.HOME,
                    on_click=lambda e: home()
                ),
                ft.TextButton(
                    "Search",
                    icon=ft.Icons.SEARCH,
                    on_click=lambda e: search()
                ),
                ft.TextButton(
                    "Your Library",
                    icon=ft.Icons.LIBRARY_MUSIC,
                    on_click=lambda e: library()
                ),
            ],
            spacing=12
        )
    )

    # PLAYER BAR

    player = ft.Container(
        bgcolor="#181818",
        padding=12,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column([title, artist], expand=True, spacing=3),
                        ft.IconButton(
                            icon=ft.Icons.SKIP_PREVIOUS,
                            on_click=previous_song
                        ),
                        play_button,
                        ft.IconButton(
                            icon=ft.Icons.SKIP_NEXT,
                            on_click=next_song
                        )
                    ],
                    alignment=ft.MainAxisAlignment.CENTER
                ),
                ft.Container(
                    bgcolor="#444444",
                    height=3,
                    border_radius=5,
                    content=ft.Container(
                        bgcolor="#1DB954",
                        width=90,
                        height=3,
                        border_radius=5
                    )
                )
            ],
            spacing=5
        )
    )

    # MAIN LAYOUT

    page.add(
        ft.Column(
            [
                ft.Row(
                    [sidebar, content],
                    expand=True,
                    spacing=0
                ),
                player
            ],
            expand=True,
            spacing=0
        )
    )

    home()


ft.run(main, assets_dir="assets")