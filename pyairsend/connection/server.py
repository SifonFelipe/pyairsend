import asyncio
import logging
from enum import StrEnum

from pyairsend.connection.session import PeerSession


class ServerStatus(StrEnum):
    STARTING = "starting"
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"


logger = logging.getLogger(__name__)


class PeerServer:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.address = f"{host}:{port}"
        self.status = ServerStatus.STOPPED

    async def start(self):
        """Start the server to listen for incoming connections."""
        self.status = ServerStatus.STARTING

        logger.debug("Starting server on %s:%d", self.host, self.port)

        try:
            self.server = await asyncio.start_server(
                self._handle_connection,  # func to handle incoming connections
                host=self.host,
                port=self.port,
            )

        except OSError as e:
            self.status = ServerStatus.FAILED
            raise OSError(f"Could not start server on {self.host}:{self.port}: {e}") from e

        logger.info("Server started on %s:%d", self.host, self.port)
        self.status = ServerStatus.RUNNING

    async def stop(self):
        """ Stop the server and close all connections """
        if self.status != ServerStatus.RUNNING:
            logger.warning("Attempted to stop server, but it is not running.")
            return

        logger.info("Stopping server on %s:%d", self.host, self.port)

        self.server.close()
        self.status = ServerStatus.STOPPED

        await self.server.wait_closed()

    async def _handle_connection(self, reader, writer):
        session = None
        peername = writer.get_extra_info('peername')

        try:
            logger.info("Incoming connection from %s", peername)

            session = PeerSession.from_streams(reader, writer)

            await asyncio.wait_for(
                session.receive_handshake(),
                timeout=5.0
            )

            # TODO: notify controller/UI about this ready peer

            accepted = True  # TODO: Implement UI logic to accept or reject the handshake
            await session.answer_handshake(accept=accepted)

            if not accepted:
                return

            logger.info(
                "Handshake accepted from %s:%d. Session is ready.",
                session.peer_address,
                session.peer_port
            )

            await self._handle_ready_session(session)

            # TODO: wait for file offer and pass it to file receiver

        except Exception as err:
            raise Exception(f"Error handling connection from {peername}") from err

        finally:
            logger.info("Closing session with %s", peername)

            if session is not None:
                await session.close()

    async def _handle_ready_session(self, session: PeerSession):
        """Handle a session that has completed the handshake and is ready for communication."""
        while True:
            try:
                message = await session.receive_message()

                # TODO: implement logic to handle different messages
                break  # For now, just break the loop to close the session

            except asyncio.IncompleteReadError:
                logger.info("Peer disconnected: %s", session.peer_address)
                break

            except Exception as error:
                raise Exception(
                    f"Error during session with {session.peer_address}:{session.peer_port}: {error}"
                ) from error
                break
