db.captures.find({}, {_id:0, capture_id:1, rows_kept:1}).sort({rows_kept:1}).forEach(c => print(c.capture_id + "  " + c.rows_kept));
print("flows Somfy-01: " + db.flows.countDocuments({capture_id:"Somfy-01"}));
