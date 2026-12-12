var t=Date.now();
db.edges.drop();
db.flows.aggregate([
 {$group:{_id:{c:'$capture_id',s:'$src_ip',d:'$dst_ip',pr:'$proto',l:'$label'},
   n:{$sum:1}, ports:{$addToSet:'$dst_port'}, sb:{$sum:'$src_bytes'}, db:{$sum:'$dst_bytes'}, t0:{$min:'$ts'}, t1:{$max:'$ts'}}},
 {$project:{n:1, n_ports:{$size:'$ports'}, sb:1, db:1, t0:1, t1:1}},
 {$out:'edges'}
],{allowDiskUse:true});
print("edges: "+db.edges.countDocuments({}));
print("minutes: "+((Date.now()-t)/60000));
