# Graphics and video

Tested with `linux-aarch64` 7.4-4 on the text console, with no desktop or display server. Screenshots were captured over HDMI.

## GPU

The Mali-T860 uses the `panfrost` driver in the stock kernel and Mesa.

```sh
glmark2-es2-drm -b jellyfish
```

![The glmark2 jellyfish scene rendered by the board](images/glmark2.jpg)

`glmark2` reported `Mali-T860 (Panfrost)`. A short run of its build, texture and shading scenes at 1920x1080 scored about 170, with the CPU at 408 MHz. That is one board's result, not a benchmark to compare against.

## Hardware video decode

Use GStreamer's `v4l2sl` elements (`gst-plugins-bad`):

| Codec | Elements after the demuxer |
| --- | --- |
| H.264 | `h264parse ! v4l2slh264dec` |
| HEVC | `h265parse ! v4l2slh265dec` |
| VP8 | `v4l2slvp8dec` |
| VP9 | `vp9parse ! v4l2slvp9dec` |

```sh
gst-launch-1.0 filesrc location=video.mp4 ! qtdemux ! h264parse ! v4l2slh264dec ! kmssink
```

For all four codecs, decoded frames matched a software decode exactly on 30-second 1080p clips, at about 30 frames a second or better.

With `kmssink force-modesetting=true` the same playback failed with `Unsupported pixel format`. Leave that option off.

![Big Buck Bunny playing through the hardware decoder](images/video-playback.jpg)

Frame from *Big Buck Bunny*, © Blender Foundation, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), [peach.blender.org](https://peach.blender.org/).

## Not tested

FFmpeg-based players, playback under a desktop, audio with video, dropped frames, and video encoding.
