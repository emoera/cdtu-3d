"""Solar time of the eight 180-frame Yibin takes, in local decimal hours."""

HOURS = (8.32, 8.65, 9.72, 10.8, 11.57, 16.38, 16.68, 14.28)


def digits(hour):
    h, m = divmod(round(hour * 60), 60)
    return f'{h:02}{m:02}'
