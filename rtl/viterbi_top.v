module viterbi_top (
    input  wire        clk,
    input  wire        rstn,
    input  wire        viterbi_enable,
    input  wire [15:0] input_data,
    output wire [7:0]  output_data,
    output wire        output_done
);

    wire       init;
    wire       en;
    wire       out_en;
    wire [1:0] rx_pair;
    wire [1:0] bm_00;
    wire [1:0] bm_01;
    wire [1:0] bm_10;
    wire [1:0] bm_11;
    wire [3:0] surv_dec;
    wire [2:0] pm_s00;
    wire [2:0] pm_s01;
    wire [2:0] pm_s10;
    wire [2:0] pm_s11;
    wire [7:0] hist_s00;
    wire [7:0] hist_s01;
    wire [7:0] hist_s10;
    wire [7:0] hist_s11;
    wire       min_en;
    wire [7:0] raw_output_data;

    // Operand isolation: freeze output_data at 8'h00 during async reset, ST_DECODE & ST_WAIT
    assign min_en      = rstn & out_en;
    assign output_data = raw_output_data & {8{min_en}};

    fsm_controller u_fsm (
        .clk            (clk),
        .rstn           (rstn),
        .viterbi_enable (viterbi_enable),
        .input_data     (input_data),
        .output_done    (output_done),
        .init           (init),
        .en             (en),
        .out_en         (out_en),
        .rx_pair        (rx_pair)
    );

    bmu u_bmu (
        .rx_pair (rx_pair),
        .bm_00   (bm_00),
        .bm_01   (bm_01),
        .bm_10   (bm_10),
        .bm_11   (bm_11)
    );

    acsu u_acsu (
        .clk      (clk),
        .rstn     (rstn),
        .init     (init),
        .en       (en),
        .bm_00    (bm_00),
        .bm_01    (bm_01),
        .bm_10    (bm_10),
        .bm_11    (bm_11),
        .surv_dec (surv_dec),
        .pm_s00   (pm_s00),
        .pm_s01   (pm_s01),
        .pm_s10   (pm_s10),
        .pm_s11   (pm_s11)
    );

    smu_re u_smu (
        .clk      (clk),
        .rstn     (rstn),
        .init     (init),
        .en       (en),
        .surv_dec (surv_dec),
        .hist_s00 (hist_s00),
        .hist_s01 (hist_s01),
        .hist_s10 (hist_s10),
        .hist_s11 (hist_s11)
    );

    min_selector u_min_sel (
        .pm_s00      (pm_s00),
        .pm_s01      (pm_s01),
        .pm_s10      (pm_s10),
        .pm_s11      (pm_s11),
        .hist_s00    (hist_s00),
        .hist_s01    (hist_s01),
        .hist_s10    (hist_s10),
        .hist_s11    (hist_s11),
        .output_data (raw_output_data)
    );

endmodule
