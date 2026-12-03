""" Tests for /backends/openflow13.py """

from unittest.mock import MagicMock, patch, AsyncMock

from napps.amlight.sdntrace import settings
from napps.amlight.sdntrace.backends.openflow13 import (
    packet_in,
    send_packet_out,
)


# pylint: disable=too-many-public-methods, too-many-lines
class TestOpenflow13:
    """Unit tests for backends.openflow13 functions"""

    COLOR_COOKIE = 0xAC00000000000001

    @staticmethod
    def _mock_switches(mock_switches, *dpids):
        """Make openflow13.Switches() return switches with the given DPIDs."""
        switches = []
        for dpid in dpids:
            switch = MagicMock()
            switch.dpid = dpid
            switches.append(switch)
        mock_switches.return_value.get_switches.return_value = switches

    @patch("napps.amlight.sdntrace.backends.openflow13.Switches")
    def test_packet_in_with_color(self, mock_switches):
        """Test packet in with color ee:ee:ee:ee:ee:01."""
        self._mock_switches(mock_switches, "00:00:00:00:00:00:00:01")
        raw = b"\x00\x15\xaf\xd58\x98\xee\xee\xee\xee\xee\x01\x08\x00testdata"
        packet_in_msg = MagicMock()
        packet_in_msg.data.value = raw
        packet_in_msg.cookie.value = self.COLOR_COOKIE
        packet_in_msg.in_port.value = 1

        event = MagicMock()
        event.source.switch = "ee:ee:ee:ee:ee:01"
        event.message.in_port = 1

        ethernet, in_port, switch = packet_in(event, packet_in_msg)

        assert ethernet.source.value == "ee:ee:ee:ee:ee:01"
        assert in_port == 1
        assert switch == "ee:ee:ee:ee:ee:01"

    @patch("napps.amlight.sdntrace.backends.openflow13.Switches")
    def test_packet_in_with_non_ee_prefixed_color(self, mock_switches):
        """Probe with a non 'ee:ee:ee:ee:ee:' color must be recognized
        (issue #125). DPID 00:00:00:00:00:40:00:03 -> ee:ee:ee:40:ee:03."""
        self._mock_switches(mock_switches, "00:00:00:00:00:40:00:03")
        raw = b"\x00\x15\xaf\xd58\x98\xee\xee\xee@\xee\x03\x08\x00testdata"
        packet_in_msg = MagicMock()
        packet_in_msg.data.value = raw
        packet_in_msg.cookie.value = self.COLOR_COOKIE
        packet_in_msg.in_port.value = 1

        event = MagicMock()
        event.source.switch = "ee:ee:ee:40:ee:03"
        event.message.in_port = 1

        ethernet, in_port, switch = packet_in(event, packet_in_msg)

        assert ethernet.source.value == "ee:ee:ee:40:ee:03"
        assert in_port == 1
        assert switch == "ee:ee:ee:40:ee:03"

    @patch("napps.amlight.sdntrace.backends.openflow13.Switches")
    def test_packet_in_wrong_cookie(self, mock_switches):
        """A PacketIn without the coloring cookie prefix is discarded
        up front, even if its source would match a switch color."""
        self._mock_switches(mock_switches, "00:00:00:00:00:00:00:01")
        raw = b"\x00\x15\xaf\xd58\x98\xee\xee\xee\xee\xee\x01\x08\x00testdata"
        packet_in_msg = MagicMock()
        packet_in_msg.data.value = raw
        packet_in_msg.cookie.value = 0xFFFFFFFFFFFFFFFF
        packet_in_msg.in_port.value = 1

        event = MagicMock()
        event.source.switch = "ee:ee:ee:ee:ee:01"

        ethernet, in_port, switch = packet_in(event, packet_in_msg)

        mock_switches.return_value.get_switches.assert_not_called()
        assert ethernet == 0
        assert in_port == 0
        assert switch == 0

    @patch("napps.amlight.sdntrace.backends.openflow13.Switches")
    def test_normal_packet_in(self, mock_switches):
        """PacketIn with the coloring cookie but a source that is not a
        known switch color is not a probe."""
        self._mock_switches(mock_switches, "00:00:00:00:00:00:00:01")
        raw = b"\x00\x15\xaf\xd58\x98\x00\x1f:>\x9a\xcf\x08\x00testdata"
        # Ethernet(destination='00:15:af:d5:38:98',
        #          source='00:1f:3a:3e:9a:cf', ether_type=0x800,
        #          data=b'testdata')
        packet_in_msg = MagicMock()
        packet_in_msg.data.value = raw
        packet_in_msg.cookie.value = self.COLOR_COOKIE
        packet_in_msg.in_port.value = 1

        event = MagicMock()
        event.source.switch = "00:1f:3a:3e:9a:cf"

        ethernet, in_port, switch = packet_in(event, packet_in_msg)

        assert ethernet == 0
        assert in_port == 0
        assert switch == 0

    def test_packet_out_with_color(self):
        """Test packet in with color ee:ee:ee:ee:ee:01."""
        data = b"\x00\x15\xaf\xd58\x98\xee\xee\xee\xee\xee\x01\x08\x00testdata"
        # Ethernet(destination='00:15:af:d5:38:98',
        #          source='ee:ee:ee:ee:ee:01', ether_type=0x800,
        #          data=b'testdata')
        controller = AsyncMock()
        switch = MagicMock()
        switch.connection.value = "00:15:af:d5:38:98"
        port = 1

        send_packet_out(controller, switch, port, data)

        # Verify that the controller sent the packet_out
        controller.buffers.msg_out.put.assert_called_once()
        called_event = controller.buffers.msg_out.put.call_args.args[0]

        # Verify the packet_out values
        assert called_event.name == "kytos/of_lldp.messages.out.ofpt_packet_out"
        assert called_event.content["destination"].value == switch.connection.value
        assert called_event.content["message"].in_port == port
        assert called_event.content["message"].data == data
        assert called_event.content["message"].actions[0].port == settings.OFPP_TABLE_13

    @patch("napps.amlight.sdntrace.backends.openflow13.of_msg_prio")
    def test_send_packet_out(self, mock_of_msg_prio) -> None:
        """Test send_packet_out."""
        controller = AsyncMock()
        send_packet_out(controller, MagicMock(), MagicMock(), MagicMock())
        assert controller.buffers.msg_out.put.call_count == 1
        assert mock_of_msg_prio.call_count == 1
