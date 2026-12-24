VIDEO_ID ?= "wNTnRM77XuE"

all: flashback_44k.m4a flashback_720p.mp4

flashback_44k.m4a:
	# command to generate flashback_44k.m4a
	yt-dlp -f 140 -o $@ "https://www.youtube.com/watch?v=$(VIDEO_ID)"

flashback_720p.mp4:
	# command to generate flashback_720p.mp4
	yt-dlp -f 136 -o $@ "https://www.youtube.com/watch?v=$(VIDEO_ID)"