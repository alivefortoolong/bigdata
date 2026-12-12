var t=Date.now();
db.edges.drop();
db.flows.aggregate([
 {$match:{capture_id:'CTU-IoT-Malware-Capture-3-1'}},
 {$group:{_id:{c:'$capture_id',s:'$src_ip',d:'$dst_ip',p:'$dst_port',pr:'$proto',l:'$label'},
   n:{$sum:1}, sb:{$sum:'$src_bytes'}, db:{$sum:'$dst_bytes'}, t0:{$min:'$ts'}, t1:{$max:'$ts'}}},
 {$out:'edges'}
],{allowDiskUse:true});
print("edges: "+db.edges.countDocuments({}));
print("secondes: "+((Date.now()-t)/1000));
print("hotes src: "+db.edges.distinct("_id.s").length);
