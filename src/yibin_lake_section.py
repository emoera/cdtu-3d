"""Y03, metric lake elevation. All positions are local to the student centre.

The lake door sill is distinct from the terrain origin. The 15 m upper
envelope is measured from that sill. The high auditorium crown keeps its
own working datum until the survey benchmark for the 20.2 m label is known.
"""
SILL = 1.70
DOOR_HEIGHT = 2.26
# The mullion grid is offset from the massing centre, with a wider left
# cheek. Inside that frame the stair must still end at site u=11.65.
GLASS_CENTRE = 1.18
GALLERY_END = 11.65 - GLASS_CENTRE
DOOR_BAY = 4


def upper_door(width, height):
    """Limits of the two operable panels in the right curtain-wall grid."""
    first = -.071*width + 1.344*1.395*min(.24*height, .071*width)
    length = .38*width-first
    pitch = length/max(3, round(length/1.382))
    return first+DOOR_BAY*pitch, first+(DOOR_BAY+2)*pitch


# Y03 001, 024, 026 and 027. Recess measured inward from the upper glass line.
ENTRIES = (-24.85, 1.12)
RECESS = 2.08
SOFFIT = 3.88
