module min_selector (
    input  wire [2:0] pm_s00,
    input  wire [2:0] pm_s01,
    input  wire [2:0] pm_s10,
    input  wire [2:0] pm_s11,
    input  wire [7:0] hist_s00,
    input  wire [7:0] hist_s01,
    input  wire [7:0] hist_s10,
    input  wire [7:0] hist_s11,
    output wire [7:0] output_data
);

    wire le_01;
    wire le_02;
    wire le_03;
    wire le_12;
    wire le_13;
    wire le_23;

    wire sel_00;
    wire sel_01;
    wire sel_10;
    wire sel_11;

    // 1-level parallel 3-bit comparators with strict tie-breaking (S00 > S01 > S10 > S11)
    assign le_01 = (pm_s00 <= pm_s01);
    assign le_02 = (pm_s00 <= pm_s10);
    assign le_03 = (pm_s00 <= pm_s11);
    assign le_12 = (pm_s01 <= pm_s10);
    assign le_13 = (pm_s01 <= pm_s11);
    assign le_23 = (pm_s10 <= pm_s11);

    assign sel_00 =  le_01 &  le_02 &  le_03;
    assign sel_01 = ~le_01 &  le_12 &  le_13;
    assign sel_10 = ~le_02 & ~le_12 &  le_23;
    assign sel_11 = ~le_03 & ~le_13 & ~le_23;

    assign output_data = ({8{sel_00}} & hist_s00) |
                         ({8{sel_01}} & hist_s01) |
                         ({8{sel_10}} & hist_s10) |
                         ({8{sel_11}} & hist_s11);

endmodule
