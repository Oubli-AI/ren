const stats = await track.getReceiverStats();
console.log('Packets lost: ', stats?.packetsLost);

