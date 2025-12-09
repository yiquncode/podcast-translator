### Extract speaker’s voice from a audio file for cloning

```shell
ffmpeg -i input.mp3 -ss 00:09:00 -t 30 -acodec pcm_s16le -ar 44100 output.wav
```

### Download audio from youtube

```shell
yt-dlp -x --audio-format mp3 https://www.youtube.com/watch?v=IDSAMqip6ms
```

### Convert wav to mp3

```shell
ffmpeg -i podcast_final.wav \
  -c:a libmp3lame \
  -b:a 96k \
  -ar 48000 \
  -ac 1 \
  output_96k_mono_48k.mp3
```