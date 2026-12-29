state U()
state V()
start 1 as U()
at U: emit U() weight 1 after 1 when 1
at U: emit V() weight 1 after 1 when 1
at V: emit U() weight 1 after 1 when 1
at V: emit V() weight 1 after 1 when 1
observe U: 1
observe V: 1
