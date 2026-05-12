#!/bin/sh
# usage: ./bmp_app.sh input.jpg output.bmp
jpegtopnm "$1" | pnmscale -xsize 800 -ysize 480 | ppmquant 31 | ppmtobmp -bpp 8 > "$2"
