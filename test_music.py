from app.services.music_service import scan_music_folder

songs = scan_music_folder("assets/music")

for song in songs:
    print("Title:", song["title"])
    print("Artist:", song["artist"])
    print("Duration:", round(song["duration"], 2), "seconds")
    print("--------------------")

print("Total songs:", len(songs))