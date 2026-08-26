module cla_adder_n2 (
    input  wire [1:0] a,
    input  wire [1:0] b,
    input  wire cin,
    output wire [1:0] sum,
    output wire cout
);
    wire [1:0] propagate;
    wire [1:0] generate_bit;
    wire [2:0] carry;
    wire [1:0] p = propagate;
    wire [1:0] g = generate_bit;
    assign propagate = a ^ b;
    assign generate_bit = a & b;
    assign carry[0] = cin;
    assign carry[1] = g[0] | (p[0] & cin);
    assign carry[2] = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
    assign sum = propagate ^ carry[1:0];
    assign cout = carry[2];
endmodule

module mixed_adder_n4_cla_cla (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire cin,
    output wire [3:0] sum,
    output wire cout
);
    wire [2:0] carry;
    assign carry[0] = cin;
    cla_adder_n2 block_0 (
        .a(a[1:0]), .b(b[1:0]),
        .cin(carry[0]), .sum(sum[1:0]),
        .cout(carry[1])
    );
    cla_adder_n2 block_1 (
        .a(a[3:2]), .b(b[3:2]),
        .cin(carry[1]), .sum(sum[3:2]),
        .cout(carry[2])
    );
    assign cout = carry[2];
endmodule
