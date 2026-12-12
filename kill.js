db.currentOp({"command.aggregate":"flows"}).inprog.forEach(o => { print(o.opid + "  " + o.secs_running + "s"); db.killOp(o.opid); });
