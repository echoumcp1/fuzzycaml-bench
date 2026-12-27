module M = struct let n = 1 end
class c = let open M in let x = print_string "once "; ref n in object method next = incr x; !x end
let () = print_int (new c)#next; print_int (new c)#next
