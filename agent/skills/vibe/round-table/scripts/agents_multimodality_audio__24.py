handle = session.say("Hello world")
handle.add_done_callback(lambda _: print("speech done"))

