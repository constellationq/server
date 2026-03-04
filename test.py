import asyncio
import socket
import signal

# Допустимые символы ДНК по IUPAC (включая неоднозначные)
VALID_DNA = set("ACGTRYSWKMBDHVN")

def is_dna_sequence(seq: str) -> bool:
    if not seq:
        return False
    return all(ch in VALID_DNA for ch in seq.upper())

async def handle_client(conn: socket.socket, addr: tuple):
    print(f"Новый клиент: {addr}")
    reader, writer = await asyncio.open_connection(sock=conn)

    try:
        while True:
            data = await reader.readline()
            if not data:
                break
            raw = data.decode().strip()
            if len(raw) > 20:
                raw = raw[:20]
                print(f"Строка от {addr} обрезана до 20 символов")

            result = "YES" if is_dna_sequence(raw) else "NO"
            print(f"Запрос от {addr}: {raw} -> {result}")

            writer.write(f"{result}\n".encode())
            await writer.drain()
    except asyncio.CancelledError:
        pass
    finally:
        print(f"Клиент {addr} отключился")
        writer.close()
        await writer.wait_closed()

async def main():
    loop = asyncio.get_running_loop()

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_address = ('127.0.0.1', 34561)
    server_socket.bind(server_address)
    server_socket.listen()
    server_socket.setblocking(False)
    print(f"Сервер запущен на {server_address}")

    stop_event = asyncio.Event()
    def stop():
        print("Получен сигнал завершения, останавливаем сервер...")
        stop_event.set()
    loop.add_signal_handler(signal.SIGINT, stop)

    async def accept_loop():
        while not stop_event.is_set():
            try:
                conn, addr = await loop.sock_accept(server_socket)
                asyncio.create_task(handle_client(conn, addr))
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Ошибка при приёме подключения: {e}")

    accept_task = asyncio.create_task(accept_loop())

    await stop_event.wait()
    accept_task.cancel()
    try:
        await accept_task
    except asyncio.CancelledError:
        pass

    server_socket.close()
    print("Сервер остановлен")

if __name__ == "__main__":
    asyncio.run(main())