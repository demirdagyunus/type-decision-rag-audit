# Confidence checks on Block B (checklist C2 and C1)

Block B V1 decisions with the schema retry substituted. Models with argmax-only output are absent (no confidence ordering).

## C2 — accuracy among the most confident decisions

| role | model | n | all | top 50% | top 20% | top 10% | confidence at top 10% |
|---|---|---:|---:|---:|---:|---:|---:|
| a2_filter | cloudflare/clef | 1000 | 0.721 | 0.778 | 0.860 | 0.900 | 0.946 |
| a2_filter | cloudflare/clef-flash | 1000 | 0.823 | 0.932 | 0.940 | 0.950 | 0.900 |
| a2_filter | meta-llama/llama-3.3-70b-instruct | 1000 | 0.841 | 0.972 | 0.990 | 0.990 | 1.000 |
| a2_filter | openai/gpt-oss-120b | 676 | 0.840 | 0.840 | 0.822 | 0.838 | 1.000 |
| a2_filter | qwen/qwen3-14b | 1000 | 0.804 | 0.922 | 0.970 | 0.970 | 1.000 |
| a2_filter | typesafe/jev-1.14 | 1000 | 0.876 | 0.964 | 0.990 | 0.990 | 0.980 |
| a3a | cloudflare/clef | 200 | 0.600 | 0.730 | 0.775 | 0.800 | 0.899 |
| a3a | cloudflare/clef-flash | 200 | 0.720 | 0.840 | 0.875 | 0.950 | 0.919 |
| a3a | meta-llama/llama-3.3-70b-instruct | 200 | 0.420 | 0.510 | 0.600 | 0.900 | 1.000 |
| a3a | qwen/qwen3-14b | 200 | 0.555 | 0.570 | 0.775 | 0.900 | 1.000 |
| a3a | typesafe/jev-1.14 | 200 | 0.635 | 0.720 | 0.725 | 0.750 | 0.910 |
| a3b | cloudflare/clef | 200 | 0.785 | 0.900 | 0.925 | 0.950 | 0.978 |
| a3b | cloudflare/clef-flash | 200 | 0.695 | 0.860 | 0.925 | 0.900 | 0.939 |
| a3b | typesafe/jev-1.14 | 200 | 0.795 | 0.950 | 1.000 | 1.000 | 1.000 |
| a4_abstention | cloudflare/clef | 150 | 0.813 | 0.920 | 0.933 | 0.867 | 0.983 |
| a4_abstention | cloudflare/clef-flash | 150 | 0.773 | 0.920 | 0.933 | 0.867 | 0.938 |
| a4_abstention | meta-llama/llama-3.3-70b-instruct | 150 | 0.807 | 0.907 | 0.933 | 0.933 | 1.000 |
| a4_abstention | qwen/qwen3-14b | 150 | 0.733 | 0.853 | 0.900 | 0.800 | 1.000 |
| a4_abstention | typesafe/jev-1.14 | 150 | 0.827 | 0.893 | 0.833 | 0.867 | 0.970 |
| a5_groundedness | meta-llama/llama-3.3-70b-instruct | 355 | 0.862 | 0.989 | 1.000 | 1.000 | 1.000 |
| a5_groundedness | qwen/qwen3-14b | 355 | 0.896 | 0.994 | 1.000 | 1.000 | 1.000 |
| a5_groundedness | typesafe/jev-1.14 | 355 | 0.749 | 0.921 | 0.930 | 0.972 | 0.970 |

## C1 — recalibration (out-of-fold, 5 folds grouped by unit)

† hard 0/1 answers (argmax only): recalibration only maps the two values to class frequencies, so the recalibrated ECE is not comparable to a graded probability.

| role | model | n | pos rate | ECE logged | ECE Platt | ECE isotonic | Brier logged | Brier Platt | Brier isotonic |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| a2_filter | anthropic/claude-haiku-5.5 † | 1000 | 0.20 | 0.163 | 0.000 | 0.000 | 0.163 | 0.116 | 0.116 |
| a2_filter | anthropic/claude-opus-5.5 † | 1000 | 0.20 | 0.130 | 0.008 | 0.008 | 0.130 | 0.082 | 0.082 |
| a2_filter | anthropic/claude-sonnet-5.5 † | 1000 | 0.20 | 0.164 | 0.000 | 0.000 | 0.164 | 0.096 | 0.096 |
| a2_filter | cloudflare/clef | 1000 | 0.20 | 0.273 | 0.021 | 0.036 | 0.203 | 0.107 | 0.110 |
| a2_filter | cloudflare/clef-flash | 1000 | 0.20 | 0.061 | 0.038 | 0.043 | 0.132 | 0.131 | 0.133 |
| a2_filter | meta-llama/llama-3.3-70b-instruct | 1000 | 0.20 | 0.143 | 0.037 | 0.041 | 0.148 | 0.118 | 0.118 |
| a2_filter | openai/gpt-5.4-nano † | 1000 | 0.20 | 0.200 | 0.013 | 0.013 | 0.200 | 0.143 | 0.143 |
| a2_filter | openai/gpt-oss-120b † | 1000 | 0.20 | 0.159 | 0.031 | 0.031 | 0.159 | 0.132 | 0.132 |
| a2_filter | qwen/qwen3-14b | 1000 | 0.20 | 0.187 | 0.029 | 0.012 | 0.186 | 0.125 | 0.122 |
| a2_filter | qwen/qwen3-30b-a3b-instruct-2507 † | 1000 | 0.20 | 0.244 | 0.000 | 0.000 | 0.244 | 0.140 | 0.140 |
| a2_filter | typesafe/jev-1.14 | 1000 | 0.20 | 0.081 | 0.047 | 0.038 | 0.099 | 0.094 | 0.091 |
| a3a | anthropic/claude-haiku-5.5 † | 200 | 0.83 | 0.390 | 0.040 | 0.040 | 0.390 | 0.128 | 0.128 |
| a3a | anthropic/claude-opus-5.5 † | 200 | 0.83 | 0.345 | 0.049 | 0.036 | 0.345 | 0.126 | 0.126 |
| a3a | anthropic/claude-sonnet-5.5 † | 200 | 0.83 | 0.500 | 0.050 | 0.050 | 0.500 | 0.133 | 0.133 |
| a3a | cloudflare/clef | 200 | 0.83 | 0.264 | 0.057 | 0.072 | 0.233 | 0.137 | 0.149 |
| a3a | cloudflare/clef-flash | 200 | 0.83 | 0.144 | 0.039 | 0.077 | 0.186 | 0.140 | 0.141 |
| a3a | meta-llama/llama-3.3-70b-instruct | 200 | 0.83 | 0.562 | 0.069 | 0.079 | 0.546 | 0.134 | 0.134 |
| a3a | openai/gpt-5.4-nano † | 200 | 0.83 | 0.470 | 0.070 | 0.070 | 0.470 | 0.136 | 0.136 |
| a3a | openai/gpt-oss-120b † | 200 | 0.83 | 0.325 | 0.062 | 0.062 | 0.325 | 0.132 | 0.132 |
| a3a | qwen/qwen3-14b | 200 | 0.83 | 0.427 | 0.059 | 0.075 | 0.419 | 0.140 | 0.138 |
| a3a | qwen/qwen3-30b-a3b-instruct-2507 † | 200 | 0.83 | 0.360 | 0.054 | 0.054 | 0.360 | 0.139 | 0.139 |
| a3a | typesafe/jev-1.14 | 200 | 0.83 | 0.271 | 0.050 | 0.101 | 0.242 | 0.138 | 0.139 |
| a4_abstention | anthropic/claude-haiku-5.5 † | 150 | 0.47 | 0.287 | 0.085 | 0.086 | 0.287 | 0.203 | 0.203 |
| a4_abstention | anthropic/claude-opus-5.5 † | 150 | 0.47 | 0.100 | 0.001 | 0.002 | 0.100 | 0.087 | 0.087 |
| a4_abstention | anthropic/claude-sonnet-5.5 † | 150 | 0.47 | 0.147 | 0.001 | 0.001 | 0.147 | 0.119 | 0.119 |
| a4_abstention | cloudflare/clef | 150 | 0.47 | 0.123 | 0.085 | 0.097 | 0.132 | 0.110 | 0.117 |
| a4_abstention | cloudflare/clef-flash | 150 | 0.47 | 0.153 | 0.112 | 0.105 | 0.150 | 0.130 | 0.135 |
| a4_abstention | meta-llama/llama-3.3-70b-instruct | 150 | 0.47 | 0.183 | 0.075 | 0.065 | 0.177 | 0.141 | 0.146 |
| a4_abstention | openai/gpt-5.4-nano † | 150 | 0.47 | 0.320 | 0.086 | 0.071 | 0.320 | 0.222 | 0.222 |
| a4_abstention | openai/gpt-oss-120b † | 150 | 0.47 | 0.187 | 0.025 | 0.026 | 0.187 | 0.150 | 0.150 |
| a4_abstention | qwen/qwen3-14b | 150 | 0.47 | 0.256 | 0.068 | 0.082 | 0.248 | 0.177 | 0.176 |
| a4_abstention | qwen/qwen3-30b-a3b-instruct-2507 † | 150 | 0.47 | 0.287 | 0.017 | 0.017 | 0.287 | 0.193 | 0.193 |
| a4_abstention | typesafe/jev-1.14 | 150 | 0.47 | 0.131 | 0.083 | 0.109 | 0.147 | 0.139 | 0.147 |
| a5_groundedness | anthropic/claude-haiku-5.5 † | 355 | 0.92 | 0.268 | 0.001 | 0.001 | 0.268 | 0.067 | 0.067 |
| a5_groundedness | anthropic/claude-opus-5.5 † | 354 | 0.92 | 0.178 | 0.029 | 0.029 | 0.178 | 0.061 | 0.061 |
| a5_groundedness | anthropic/claude-sonnet-5.5 † | 354 | 0.92 | 0.212 | 0.014 | 0.014 | 0.212 | 0.063 | 0.063 |
| a5_groundedness | meta-llama/llama-3.3-70b-instruct | 355 | 0.92 | 0.130 | 0.020 | 0.017 | 0.127 | 0.057 | 0.054 |
| a5_groundedness | openai/gpt-5.4-nano † | 355 | 0.92 | 0.217 | 0.008 | 0.008 | 0.217 | 0.064 | 0.064 |
| a5_groundedness | openai/gpt-oss-120b † | 355 | 0.92 | 0.115 | 0.006 | 0.006 | 0.115 | 0.053 | 0.053 |
| a5_groundedness | qwen/qwen3-14b | 355 | 0.92 | 0.107 | 0.023 | 0.022 | 0.103 | 0.058 | 0.051 |
| a5_groundedness | qwen/qwen3-30b-a3b-instruct-2507 † | 355 | 0.92 | 0.065 | 0.007 | 0.007 | 0.065 | 0.056 | 0.056 |
| a5_groundedness | typesafe/jev-1.14 | 355 | 0.92 | 0.205 | 0.022 | 0.043 | 0.169 | 0.075 | 0.078 |
