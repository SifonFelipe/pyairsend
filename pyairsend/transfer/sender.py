from pyairsend.protocol.messages import (
    ChunkMessage, ControlMessage,
    CHUNK_HEADER, MAX_CHUNK_PAYLOAD_SIZE,
    MessageType,
)


class FileSender:
    def __init__(self, peer_session):
        self.peer_session = peer_session  # session with the peer
        self.last_chunk_n_sent = 0

    async def send_file(self, file_path):
        """Send a file to the connected peer."""
        self.peer_session.assure_connected()  # Ensure the session is connected

        try:
            # Open the file in binary mode
            with open(file_path, 'rb') as f:
                # Read the file in chunks
                while True:
                    chunk = f.read(MAX_CHUNK_PAYLOAD_SIZE)  # Read 1MB at a time
                    if not chunk:
                        break  # End of file

                    # Send the chunk to the peer
                    await self.client.send_chunk(chunk)
                    self.last_chunk_n_sent += 1

            print(f"File {file_path} sent successfully.")
        except Exception as e:
            print(f"Error sending file {file_path}: {e}")

