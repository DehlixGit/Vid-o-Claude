# Vid-o-Claude

Vidéos de paroles verticales (1080x1920) façon glitch noir / blanc / rouge pour TikTok.

- `videos/jingle_bells_dark.mp4` : vidéo prête à poster (62 s)
- `generer.py` : fabrique la vidéo à partir d'un son et de paroles minutées
- `videos/im_a_star_demo_rose.mp4` : démo du style rose (62 s), musique et paroles originales (`demo/star.py`)
- `demo/musique.py` : fabrique la musique et les paroles de la démo (morceaux du domaine public)

## Faire une autre chanson

    pip install numpy scipy opencv-python-headless pillow soundfile pyworld   # + ffmpeg
    python3 generer.py --audio son.mp3 --paroles paroles.lrc --debut 45 --duree 62 \
        --signature "@monpseudo" --sortie videos/titre.mp4

- `--debut` : seconde de la chanson où commence l'extrait
- `--style rose` : lettres une à une, fonds noir / blanc / rose (`glitch` par défaut) ; les mots `*forts*` passent seuls en grand, `~R` colle une syllabe au mot précédent, `--signature "★"` dessine une étoile
- `--muet` : vidéo sans son, à associer au son officiel dans TikTok
- `--apercu 1 5 10` : planche d'images PNG au lieu de la vidéo

Format des paroles (`.lrc`, temps de la chanson complète) :

    [debris:75-90]                               particules entre 75 s et 90 s (facultatif)
    [00:45.20] une ligne avec un mot *rouge*     mots répartis automatiquement
    [00:47.10] <00:47.10>calage <00:47.60>exact  calage mot par mot

`demo/musique.py` demande aussi les paquets `espeak-ng mbrola mbrola-us1 mbrola-us2`.
Police : Bodoni Moda (licence OFL, `polices/OFL.txt`).
