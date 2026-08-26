module cla_adder_n4 (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire cin,
    output wire [3:0] sum,
    output wire cout
);
    wire [3:0] propagate;
    wire [3:0] generate_bit;
    wire [4:0] carry;
    wire [3:0] p = propagate;
    wire [3:0] g = generate_bit;
    assign propagate = a ^ b;
    assign generate_bit = a & b;
    assign carry[0] = cin;
    assign carry[1] = g[0] | (p[0] & cin);
    assign carry[2] = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
    assign carry[3] = g[2] | (p[2] & g[1]) | (p[2] & p[1] & g[0]) | (p[2] & p[1] & p[0] & cin);
    assign carry[4] = g[3] | (p[3] & g[2]) | (p[3] & p[2] & g[1]) | (p[3] & p[2] & p[1] & g[0]) | (p[3] & p[2] & p[1] & p[0] & cin);
    assign sum = propagate ^ carry[3:0];
    assign cout = carry[4];
endmodule

module mixed_adder_n16_cla_cla_cla_cla (
    input  wire [15:0] a,
    input  wire [15:0] b,
    input  wire cin,
    output wire [15:0] sum,
    output wire cout
);
    wire [4:0] carry;
    assign carry[0] = cin;
    cla_adder_n4 block_0 (
        .a(a[3:0]), .b(b[3:0]),
        .cin(carry[0]), .sum(sum[3:0]),
        .cout(carry[1])
    );
    cla_adder_n4 block_1 (
        .a(a[7:4]), .b(b[7:4]),
        .cin(carry[1]), .sum(sum[7:4]),
        .cout(carry[2])
    );
    cla_adder_n4 block_2 (
        .a(a[11:8]), .b(b[11:8]),
        .cin(carry[2]), .sum(sum[11:8]),
        .cout(carry[3])
    );
    cla_adder_n4 block_3 (
        .a(a[15:12]), .b(b[15:12]),
        .cin(carry[3]), .sum(sum[15:12]),
        .cout(carry[4])
    );
    assign cout = carry[4];
endmodule
