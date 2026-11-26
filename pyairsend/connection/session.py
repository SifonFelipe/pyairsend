# PeerSession stuff, connect, disconnect, status, etc.
import asyncio
import logging
from enum import StrEnum

from pyairsend.transport.socket_io import receive_message, send_control
from pyairsend.protocol.messages import MessageType


class ConnectionStatus(StrEnum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    NEGOTIATING = "negotiating"
    READY = "ready"


CONNECTED_STATUSES = {
    ConnectionStatus.CONNECTED,
    ConnectionStatus.NEGOTIATING,
    ConnectionStatus.READY
}

DISCONNECTED_STATUSES = {
    ConnectionStatus.DISCONNECTED,
    ConnectionStatus.CONNECTING
}


class PeerSessionError(Exception):
    """ Base class for exceptions in PeerSession. """
    pass


class RejectedHandshake(PeerSessionError):
    """ Exception raised when a handshake is rejected by the peer. """
    pass


class PeerIsNotAvailable(PeerSessionError):
    """ Exception raised when the peer is not available for connection. """
    pass


class InvalidMessageType(PeerSessionError):
    """ Exception raised when an unexpected message type is received. """
    pass


logger = logging.getLogger(__name__)
# TODO: FileReceiver and FileSender


class PeerSession:
    """
    Represents a session with a peer,
    managing the connection state and communication.
    """
    def __init__(self, peer_address: str, peer_port: int):
        self.peer_address = peer_address
        self.peer_port = peer_port

        self.reader = None  # asyncio.StreamReader
        self.writer = None  # asyncio.StreamWriter

        self.current_status = ConnectionStatus.DISCONNECTED

    @classmethod
    def from_streams(cls, reader, writer):
        """ Create a PeerSession from existing streams. """
        peername = writer.get_extra_info('peername')
        logger.debug("Creating PeerSession from streams with peername: %s", peername)

        if peername is None:
            raise ValueError("Cannot determine peer address and port from streams.")

        peer_address, peer_port = peername[0], peername[1]
        session = cls(peer_address, peer_port)

        session.reader = reader
        session.writer = writer
        session.current_status = ConnectionStatus.CONNECTED

        logger.info("PeerSession created for %s:%d", peer_address, peer_port)
        return session

    @property
    def address(self):
        return (self.peer_address, self.peer_port)

    def assure_connected(self):
        """
        Assures that the session is connected
        before performing operations that require a connection.
        """
        if self.current_status in DISCONNECTED_STATUSES or \
            self.reader is None or self.writer is None:
            raise PeerIsNotAvailable("PeerSession is not connected.")

    async def close(self):
        """ closes the session and cleans up resources """
        if self.current_status == ConnectionStatus.DISCONNECTED and self.writer is None:
            return  # Already closed

        logger.debug("Closing PeerSession with %s:%d", self.peer_address, self.peer_port)

        try:
            if self.writer is not None:
                if not self.writer.is_closing():
                    self.writer.close()

                await self.writer.wait_closed()

        except OSError as exc:
            logger.debug(
                "Socket error while closing PeerSession with %s:%d: %s",
                self.peer_address, self.peer_port, str(exc)
            )

        finally:
            self.reader = None
            self.writer = None
            self.current_status = ConnectionStatus.DISCONNECTED

            logger.info("PeerSession with %s:%d closed", self.peer_address, self.peer_port)

    async def connect(self):
        """ Establishes a connection to the peer. """
        logger.debug("Attempting to connect to peer at %s:%d", self.peer_address, self.peer_port)

        if self.current_status in CONNECTED_STATUSES:
            return  # Already connected

        self.current_status = ConnectionStatus.CONNECTING

        try:
            self.reader, self.writer = await asyncio.wait_for(
                asyncio.open_connection(self.peer_address, self.peer_port),
                timeout=10
            )

            self.current_status = ConnectionStatus.CONNECTED

        except (OSError, TimeoutError) as err:
            await self.close()  # Ensure resources are cleaned up
            raise PeerIsNotAvailable(
                f"Could not connect to peer at {self.peer_address}:{self.peer_port}"
            ) from err

        logger.info("Connected to peer at %s:%d", self.peer_address, self.peer_port)

    async def send_handshake(self):
        """ Send a handshake message to the peer and await response. """
        logger.debug("Sending handshake to peer at %s:%d", self.peer_address, self.peer_port)

        self.assure_connected()

        # Send a HELLO message to the peer, await response
        self.current_status = ConnectionStatus.NEGOTIATING
        await send_control(self.writer, MessageType.HELLO, "")

        message = await receive_message(self.reader)

        if message.message_type == MessageType.HELLO_ACCEPT:
            self.current_status = ConnectionStatus.READY

        elif message.message_type == MessageType.HELLO_REJECT:
            self.current_status = ConnectionStatus.CONNECTED
            raise RejectedHandshake("Handshake rejected by peer.")

        else:
            self.current_status = ConnectionStatus.CONNECTED
            raise InvalidMessageType("Unexpected message type received during handshake.")

        logger.info(
            "Handshake completed with peer at %s:%d, session is ready.",
            self.peer_address, self.peer_port
        )

    async def answer_handshake(self, *, accept):
        """ answers to handshake request from peer, either accept or reject """
        self.assure_connected()

        self.current_status = ConnectionStatus.NEGOTIATING

        try:
            if accept:
                await self.accept_handshake()
            else:
                await self.reject_handshake()

        except Exception:
            self.current_status = ConnectionStatus.CONNECTED
            raise

        logger.info(
            "Handshake %s with peer at %s:%d, session is %s.",
            "accepted" if accept else "rejected",
            self.peer_address, self.peer_port,
            self.current_status.value
        )

        return self.current_status == ConnectionStatus.READY

    async def accept_handshake(self):
        await send_control(self.writer, MessageType.HELLO_ACCEPT, "")
        self.current_status = ConnectionStatus.READY

    async def reject_handshake(self):
        await send_control(self.writer, MessageType.HELLO_REJECT, "")
        self.current_status = ConnectionStatus.CONNECTED

    async def receive_handshake(self):
        """ wait for and validate a HELLO sent by the connected peer """
        logger.debug("Waiting for handshake from peer at %s:%d", self.peer_address, self.peer_port)
        self.assure_connected()

        # Wait for a HELLO message from the peer
        message = await receive_message(self.reader)

        if message.message_type != MessageType.HELLO:
            raise InvalidMessageType("Expected HELLO message from peer.")

        self.current_status = ConnectionStatus.NEGOTIATING

        logger.info(
            "Received handshake from peer at %s:%d, session is negotiating.",
            self.peer_address, self.peer_port
        )

    async def receive_message(self):
        """ Receive a message from the peer. """
        self.assure_connected()
        return await receive_message(self.reader)
