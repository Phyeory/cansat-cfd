# Source this for plotting (numpy/matplotlib/scipy) and the Gmsh Python API.
PY=/nix/store/hx7126sihp5cwj1fk5p4yklh493qsayd-python3-3.14.11/bin/python3.14
GMSH=/nix/store/0vncynshlhyvb70xm1wb229h8wfc26q3-gmsh-4.15.2
GLIBC244=/nix/store/ac5h8lk39s9f5i01hb2q977q236md5bh-glibc-2.44-94/lib
_mk() {
  local d
  d=$(ls -d /nix/store/*-python3.14-$1*/lib/python3.14/site-packages 2>/dev/null | head -1)
  if [ -n "$d" ]; then PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}$d"; fi
}
PYTHONPATH=
for p in numpy-2.5.1 matplotlib-3.11.2 contourpy-1.4.0 cycler-0.12.1 fonttools-4.66.0 kiwisolver-1.5.1 packaging-26.4 pillow-13.0.0 pyparsing-3.3.2 python-dateutil-4.0.0 six-1.17.0 scipy-1.17.1; do _mk "$p"; done
export MPLBACKEND=Agg
export PYTHONPATH
