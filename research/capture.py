import os, time, select
fd = os.open('/dev/hidraw61', os.O_RDONLY | os.O_NONBLOCK); t0 = time.time()
print('PRESS BUTTON 10 NOW (20 s)', flush=True)
while time.time() - t0 < 20:
    if select.select([fd], [], [], 0.1)[0]:
        print(f'{time.time()-t0:6.3f}s', os.read(fd, 64).hex(' '), flush=True)
