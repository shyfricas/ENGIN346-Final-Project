#include "cmd.h"
#include "config.h"
#include "UART.h"
#include "trigger.h"
#include "capture.h"
#include "load.h"
#include "OLED.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

// one reply per command: OK or ERR <code> <reason>
// ERR 1 unknown command
// ERR 2 bad argument
// ERR 3 busy (capture running)
// ERR 4 not implemented yet
// ERR 5 trigger is off

static int read_number(char *s, uint32_t *value) {
	char *end;
	if (s == 0 || *s == 0)
		return 0;
	*value = strtoul(s, &end, 10);
	return (*end == 0);
}

static int read_rate(char *arg, uint32_t *hz) {
	if (arg == 0) {
		*hz = TRIG_DEFAULT_HZ;
		return 1;
	}
	if (!read_number(arg, hz) || *hz < TRIG_MIN_HZ || *hz > TRIG_MAX_HZ) {
		printf("ERR 2 rate must be %u to %u\n", TRIG_MIN_HZ, TRIG_MAX_HZ);
		return 0;
	}
	return 1;
}

static const char *trig_name(void) {
	if (trig_type == TRIG_HW) return "HW";
	if (trig_type == TRIG_SW) return "SW";
	return "OFF";
}

static const char *state_name(void) {
	if (cap_state == CAP_CAPTURING) return "CAPTURING";
	if (cap_state == CAP_DONE) return "DUMPING";
	return "IDLE";
}

// trigger, path, load, capture state, last capture
// only called between captures
void Status_Show(const char *state) {
	char s[24];

	if (!oled_ok)
		return;

	OLED_Line(0, "P2 TIMESTAMP UNIT");

	if (trig_type == TRIG_OFF)
		sprintf(s, "TRIG OFF");
	else
		sprintf(s, "TRIG %s %u HZ", trig_name(), trig_hz);
	OLED_Line(1, s);

	OLED_Line(2, "PATH ISR");

	if (load_mode == LOAD_STORM)
		sprintf(s, "LOAD STORM %u US", load_us);
	else if (load_mode == LOAD_UART)
		sprintf(s, "LOAD UART");
	else
		sprintf(s, "LOAD IDLE");
	OLED_Line(3, s);

	sprintf(s, "STATE %s", state);
	OLED_Line(4, s);

	sprintf(s, "LAST E %u S %u", n_trig, n_strobe);
	OLED_Line(5, s);

	sprintf(s, "OVERCAPTURE %u", n_overcapture);
	OLED_Line(6, s);

	OLED_Line(7, "LAT MED - MAX - US");
}

void Cmd_Handle(void) {
	char line[LINE_MAX];
	char *cmd, *arg, *arg2;
	uint32_t i, n;

	for (i=0; i<LINE_MAX; i++)
		line[i] = line_buf[i];
	line[LINE_MAX-1] = 0;
	line_ready = 0;

	cmd = strtok(line, " ");
	arg = strtok(0, " ");
	arg2 = strtok(0, " ");
	if (cmd == 0)
		return; // empty line

	if (cap_state != CAP_IDLE) {
		printf("ERR 3 busy\n");
		return;
	}

	if (strcmp(cmd, "TRIG") == 0) {
		if (!read_rate(arg, &n))
			return;
		Trigger_Set(n);
		printf("OK\n");
		Status_Show("IDLE");
	}
	else if (strcmp(cmd, "TRIGSW") == 0) {
		if (!read_rate(arg, &n))
			return;
		Trigger_SetSW(n);
		printf("OK\n");
		Status_Show("IDLE");
	}
	else if (strcmp(cmd, "TRIGOFF") == 0) {
		Trigger_Off();
		printf("OK\n");
		Status_Show("IDLE");
	}
	else if (strcmp(cmd, "LOAD") == 0) {
		if (arg != 0 && strcmp(arg, "IDLE") == 0)
			Load_Set(LOAD_IDLE, 0);
		else if (arg != 0 && strcmp(arg, "UART") == 0)
			Load_Set(LOAD_UART, 0);
		else if (arg != 0 && strcmp(arg, "STORM") == 0) {
			if (!read_number(arg2, &n) || n == 0 || n > STORM_MAX_US) {
				printf("ERR 2 STORM us must be 1 to %u\n", STORM_MAX_US);
				return;
			}
			Load_Set(LOAD_STORM, n);
		}
		else {
			printf("ERR 2 LOAD IDLE, UART or STORM <us>\n");
			return;
		}
		printf("OK\n");
		Status_Show("IDLE");
	}
	else if (strcmp(cmd, "CAPTURE") == 0) {
		if (!read_number(arg, &n) || n == 0 || n > CAPTURE_MAX) {
			printf("ERR 2 n must be 1 to %u\n", CAPTURE_MAX);
			return;
		}
		if (trig_type == TRIG_OFF) {
			printf("ERR 5 trigger is off\n");
			return;
		}
		printf("OK\n");
		Status_Show("CAPTURING"); // the display stays idle from here until the dump
		Capture_Start(n);
	}
	else if (strcmp(cmd, "STAT?") == 0) {
		// OK STAT,<trigger>,<hz>,<psc>,<arr>,<path>,<load>,<state>,<overcaptures>
		printf("OK STAT,%s,%u,%u,%u,ISR,", trig_name(), trig_hz, trig_psc, trig_arr);
		if (load_mode == LOAD_STORM)
			printf("STORM%u,", load_us);
		else if (load_mode == LOAD_UART)
			printf("UART,");
		else
			printf("IDLE,");
		printf("%s,%u\n", state_name(), n_overcapture);
	}
	else if (strcmp(cmd, "ZERO") == 0 || strcmp(cmd, "PATH") == 0 ||
	         strcmp(cmd, "LATENCY") == 0) {
		printf("ERR 4 not implemented yet\n");
	}
	else {
		printf("ERR 1 unknown command\n");
	}
}
