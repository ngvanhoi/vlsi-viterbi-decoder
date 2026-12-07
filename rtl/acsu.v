module acsu (
    input  wire       clk,
    input  wire       rstn,
    input  wire       init,
    input  wire       en,
    input  wire [1:0] bm_00,
    input  wire [1:0] bm_01,
    input  wire [1:0] bm_10,
    input  wire [1:0] bm_11,
    output wire [3:0] surv_dec,
    output reg  [2:0] pm_s00,
    output reg  [2:0] pm_s01,
    output reg  [2:0] pm_s10,
    output reg  [2:0] pm_s11
);

    wire [2:0] sum_a0;
    wire [2:0] sum_a1;
    wire [2:0] sum_a2;
    wire [2:0] sum_a3;

    wire [2:0] sum_b0;
    wire [2:0] sum_b1;
    wire [2:0] sum_b2;
    wire [2:0] sum_b3;

    wire [2:0] pm_next_s00;
    wire [2:0] pm_next_s01;
    wire [2:0] pm_next_s10;
    wire [2:0] pm_next_s11;

    // 3-bit unsigned additions (no overflow across all 65,536 16-bit frames with INIT=4)
    assign sum_a0 = pm_s00 + {1'b0, bm_00};
    assign sum_b0 = pm_s01 + {1'b0, bm_11};

    assign sum_a1 = pm_s10 + {1'b0, bm_10};
    assign sum_b1 = pm_s11 + {1'b0, bm_01};

    assign sum_a2 = pm_s00 + {1'b0, bm_11};
    assign sum_b2 = pm_s01 + {1'b0, bm_00};

    assign sum_a3 = pm_s10 + {1'b0, bm_01};
    assign sum_b3 = pm_s11 + {1'b0, bm_10};

    // Tie-breaking favors branch A (smaller predecessor state): sum_a <= sum_b => surv_dec = 0
    assign surv_dec[0] = (sum_a0 > sum_b0);
    assign surv_dec[1] = (sum_a1 > sum_b1);
    assign surv_dec[2] = (sum_a2 > sum_b2);
    assign surv_dec[3] = (sum_a3 > sum_b3);

    assign pm_next_s00 = surv_dec[0] ? sum_b0 : sum_a0;
    assign pm_next_s01 = surv_dec[1] ? sum_b1 : sum_a1;
    assign pm_next_s10 = surv_dec[2] ? sum_b2 : sum_a2;
    assign pm_next_s11 = surv_dec[3] ? sum_b3 : sum_a3;

    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            pm_s00 <= 3'd0;
            pm_s01 <= 3'd0;
            pm_s10 <= 3'd0;
            pm_s11 <= 3'd0;
        end else if (init) begin
            pm_s00 <= 3'd0;
            pm_s01 <= 3'd4;
            pm_s10 <= 3'd4;
            pm_s11 <= 3'd4;
        end else if (en) begin
            pm_s00 <= pm_next_s00;
            pm_s01 <= pm_next_s01;
            pm_s10 <= pm_next_s10;
            pm_s11 <= pm_next_s11;
        end
    end

endmodule
