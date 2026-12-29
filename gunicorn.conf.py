# gunicorn reads this file from the directory it starts in.
# With a single thread, one connection that sends nothing would block every player until the timeout.
threads = 4
