"""
 sdntrace settings
"""

# Default field used to define color
# It will be updated by shared.colors.Colors()
COLOR_FIELD = "dl_src"
COLOR_VALUE = "ee:ee:ee:ee:ee:"

# Must match coloring's settings.COOKIE_PREFIX (probe PacketIn filter).
COLORING_COOKIE_PREFIX = 0xAC

# OpenFlow PacketOut Action OFPP_TABLE for OF1.3
OFPP_TABLE_13 = 4294967289

# Number of Parallel Traces allowed
PARALLEL_TRACES = 10

# URL for coloring app
COLORS_URL = "http://localhost:8181/api/amlight/coloring/colors"

# Timeout to wait for packet-in
TIMEOUT = 0.5

# Maximum number of finished trace results kept in memory
RESULTS_QUEUE_MAX_SIZE = 1000
