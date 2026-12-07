module fsm_controller (
    input  wire        clk,
    input  wire        rstn,
    input  wire        viterbi_enable,
    input  wire [15:0] input_data,
    output wire        output_done,
    output wire        init,
    output wire        en,
    output wire        out_en,
    output wire [1:0]  rx_pair
);

    // Bit 1 marks decoding/hold phases (out_en = ~state[1])
    localparam [1:0] ST_IDLE   = 2'b00;
    localparam [1:0] ST_DECODE = 2'b10;
    localparam [1:0] ST_WAIT   = 2'b11;
    localparam [1:0] ST_DONE   = 2'b01;

    reg  [1:0]  state;
    reg  [1:0]  next_state;
    reg  [2:0]  step_cnt;
    reg  [13:0] in_shift_reg;
    wire        cnt_done;

    assign cnt_done    = (step_cnt == 3'd7);
    assign init        = (state == ST_IDLE) & viterbi_enable;
    assign en          = (state == ST_DECODE) & ~cnt_done;
    assign out_en      = ~state[1];
    assign output_done = (state == ST_DONE);
    assign rx_pair     = init ? input_data[15:14] : in_shift_reg[13:12];

    // 1. State Register
    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            state <= ST_IDLE;
        end else begin
            state <= next_state;
        end
    end

    // 2. Next-State Logic (4-state covered completely)
    always @(*) begin
        next_state = ST_IDLE;
        case (state)
            ST_IDLE: begin
                if (viterbi_enable) begin
                    next_state = ST_DECODE;
                end else begin
                    next_state = ST_IDLE;
                end
            end
            ST_DECODE: begin
                if (cnt_done) begin
                    next_state = ST_WAIT;
                end else begin
                    next_state = ST_DECODE;
                end
            end
            ST_WAIT: begin
                next_state = ST_DONE;
            end
            ST_DONE: begin
                next_state = ST_IDLE;
            end
        endcase
    end

    // Datapath Registers: step_cnt[2:0] and in_shift_reg[13:0]
    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            step_cnt     <= 3'd0;
            in_shift_reg <= 14'd0;
        end else if (init) begin
            step_cnt     <= 3'd0;
            in_shift_reg <= input_data[13:0];
        end else if (en) begin
            step_cnt     <= step_cnt + 3'd1;
            in_shift_reg <= {in_shift_reg[11:0], 2'b00};
        end
    end

endmodule
