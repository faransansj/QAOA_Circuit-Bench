read_liberty /work/benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib
read_verilog /work/benchmarks/csla_nangate45_repro_v1/netlist/mapped.v
link_design carry_select_adder
read_sdc /work/benchmarks/csla_nangate45_repro_v1/constraints/baseline.sdc
report_checks -path_delay max -fields {slew cap input_pins} -digits 6
report_worst_slack -max -digits 6
report_tns -digits 6
report_check_types -max_slew -max_fanout -violators
