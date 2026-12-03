CXX ?= g++
CXXFLAGS := -std=c++20 -O2 -Wall -Wextra -Werror -pedantic
BUILD_DIR ?= ../../build/kernels

KERNELS := cavity_d2q9 gruppen_qss34 rhs_vertrag calendar_bench
TARGETS := $(addprefix $(BUILD_DIR)/,$(KERNELS))

.PHONY: all test clean

all: $(TARGETS)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/%: %.cpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $< -o $@

test: all
	$(BUILD_DIR)/cavity_d2q9 --verify --n 21 --steps 50
	$(BUILD_DIR)/gruppen_qss34 --self-check --n 13 --t-end 0.05
	$(BUILD_DIR)/rhs_vertrag --self-check
	$(BUILD_DIR)/calendar_bench --self-check --events 2000

clean:
	rm -rf $(BUILD_DIR)
