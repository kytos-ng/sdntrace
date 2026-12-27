"""
    Module to transparently process OpenFlow requests,
"""


import napps.amlight.sdntrace.backends.openflow13 as openflow13
from kytos.core import log


def process_packet_in(event):
    """

    Args:
        event
    Return:
        ethernet: frame
        in_port: incoming port
        switch: incoming switch
    """
    of_version = event.content['message'].header.version
    if of_version.value == 4:
        return openflow13.packet_in(event, event.content['message'])

    log.error("Invalid OpenFlow version")
    return 0, 0, 0

def send_packet_out(controller, switch, port, data):
    """ Just prepare and send a PacketOut used by
    the Tracer.

    Args:
        controller: Kytos controller
        switch: OpenFlow datapath
        port: in_port
        data: Ethernet frame
    Return:
        True if the PacketOut was sent, False otherwise
    """
    if switch.connection is None or not switch.connection.is_alive():
        log.error(f"Switch {switch.dpid} is not connected")
        return False

    features = getattr(switch, "features", None)
    # of_core only supports OpenFlow 1.3, so if the features reply has not
    # been processed yet (e.g. right after a controller restart) assume 1.3.
    of_version = features.header.version if features is not None else None

    if of_version is None or of_version.value == 4:
        openflow13.send_packet_out(controller, switch, port, data)
        return True
    else:
        log.error("Invalid OpenFlow version")
        return False
