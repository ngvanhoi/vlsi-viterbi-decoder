module bmu (
    input  wire [1:0] rx_pair,
    output wire [1:0] bm_00,
    output wire [1:0] bm_01,
    output wire [1:0] bm_10,
    output wire [1:0] bm_11
);

    wire rx1;
    wire rx2;
    wire s;

    assign rx1 = rx_pair[1];
    assign rx2 = rx_pair[0];
    assign s   = rx1 ^ rx2;

    assign bm_00 = { rx1 &  rx2,  s};
    assign bm_01 = { rx1 & ~rx2, ~s};
    assign bm_10 = {~rx1 &  rx2, ~s};
    assign bm_11 = {~rx1 & ~rx2,  s};

endmodule
