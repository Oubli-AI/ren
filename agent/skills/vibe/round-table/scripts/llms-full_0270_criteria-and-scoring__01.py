ctx.tagger.add("appointment:booked")
ctx.tagger.add("voicemail:true")
ctx.tagger.remove("voicemail:true")

# Adds lk.success or lk.fail. A session can only have one of the two.
ctx.tagger.success(reason="Booking completed")
ctx.tagger.fail(reason="User hung up")

