# BENCHMARK-DEFINED SYNTHETIC constraints; not recovered production conditions.
create_clock -name virtual_clk -period 10.000
set_input_delay 0.000 -clock virtual_clk [all_inputs]
set_output_delay 0.000 -clock virtual_clk [all_outputs]
set_driving_cell -lib_cell BUF_X1 -pin A [all_inputs]
set_load 3.898636 [all_outputs]
set_max_fanout 10 [current_design]
set_max_transition 0.500 [current_design]
