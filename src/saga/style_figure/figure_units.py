## { MODULE

##
## === UNITS
##

## figure sizes are given in cm and text sizes in pt, the two units a page is specified
## in; inches appear only where Matplotlib insists on them
CM_PER_INCH: float = 2.54
PT_PER_INCH: float = 72.0
PT_PER_CM: float = PT_PER_INCH / CM_PER_INCH

## sampling density for a saved raster, per cm of figure size; 250 is roughly 635 dpi,
## which is what line art wants in print
DEFAULT_PIXELS_PER_CM: float = 250.0

## } MODULE
