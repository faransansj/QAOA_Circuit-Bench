module csla_adder_n32 (
    input  wire [31:0] a,
    input  wire [31:0] b,
    input  wire cin,
    output wire [31:0] sum,
    output wire cout
);
    wire [15:0] sum_low;
    wire carry_low;
    wire [15:0] sum_high_0;
    wire [15:0] sum_high_1;
    wire carry_high_0;
    wire carry_high_1;
    assign {carry_low, sum_low} = a[15:0] + b[15:0] + cin;
    assign {carry_high_0, sum_high_0} =
        a[31:16] + b[31:16] + 1'b0;
    assign {carry_high_1, sum_high_1} =
        a[31:16] + b[31:16] + 1'b1;
    assign sum[15:0] = sum_low;
    assign sum[31:16] = carry_low ? sum_high_1 : sum_high_0;
    assign cout = carry_low ? carry_high_1 : carry_high_0;
endmodule
