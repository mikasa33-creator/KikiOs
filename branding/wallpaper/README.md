# KikiOS wallpapers

Original KikiOS Tiger Shark Cyan desktop wallpapers:
- kikios-default.png — official KikiOS desktop wallpaper and XFCE default.
- kikios-gaming.png — gaming-oriented KikiOS wallpaper.
- kikios-minimal.png — darker, lower-distraction KikiOS wallpaper.

All three images are 3840x2160 PNG files. The build copies them into:
/usr/share/backgrounds/kikios/

The default desktop profile in /etc/skel and the XFCE first-session defaults both select:
/usr/share/backgrounds/kikios/kikios-default.png

The desktop helper refuses to silently continue if that KikiOS wallpaper is missing,
so the installed live desktop does not intentionally fall back to Debian artwork.
