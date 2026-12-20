# Workload W2 as ONE nonlinear program: the K load scenarios become K periods of
# ExaModelsPower's multi-period model, with the ramp limit opened so the periods are
# independent. This is MadNLP's strongest way to use a GPU on many scenarios, and it
# belongs in any throughput comparison beside the one-at-a-time arm.
#
#   julia --project=julia/env julia/run_exa_stacked.jl --instances instances --out results \
#         --case ACTIVSg200 --arm madnlp_gpu [--chunk 64] [--preset condensed] [--tol 1e-8] [--repeat 0]
#
# The scenarios of a chunk converge together or not at all. Each scenario's solution is
# written separately and judged by the neutral verifier against its own instance file,
# which is also the check that stacking solved the same problems.
#
# NOT executed by its author. Run the smoke test in README.md before trusting a number.

const OPT = let o = Dict{String,String}(); i = 1
    while i <= length(ARGS)
        if i < length(ARGS) && !startswith(ARGS[i+1], "--"); o[ARGS[i][3:end]] = ARGS[i+1]; i += 2
        else o[ARGS[i][3:end]] = "true"; i += 1 end
    end; o end
const ARM = get(OPT, "arm", "madnlp_gpu")
const GPU = ARM == "madnlp_gpu"

import Pkg
using DelimitedFiles
using ExaModels, ExaModelsPower
if GPU
    using CUDA, CuMadNLP
    const MAD = CuMadNLP.MadNLPCore
elseif ARM == "madnlp_cpu"
    using MadNLP
    const MAD = MadNLP.MadNLPCore
else
    error("the stacked runner supports --arm madnlp_gpu or madnlp_cpu")
end
include(joinpath(@__DIR__, "common.jl"))

const TOL = getnum(OPT, "tol", 1e-8)
const PRESET = getopt(OPT, "preset", "default")
const MAXWALL = getnum(OPT, "max-wall", 3600.0)

function solver_kwargs()
    kw = Dict{Symbol,Any}(:tol => TOL, :print_level => MAD.ERROR, :max_wall_time => MAXWALL)
    PRESET == "condensed" && (kw[:preset] = MAD.CondensedPreset)
    PRESET == "shifted" && (kw[:preset] = MAD.ShiftedPreset)
    PRESET == "augmented" && (kw[:preset] = MAD.AugmentedPreset)
    return kw
end

"Solve the scenarios in columns `cols` of the load tables as one stacked program."
function solve_stack(base_file, pd, qd, cols, kw)
    backend = GPU ? CUDABackend() : nothing
    t0 = time_ns()
    # The two path arguments are unused once `pd` and `qd` are given as keywords.
    # corrective_action_ratio = 1 makes the ramp limit pmax - pmin, which never binds.
    model, vars, cons = mpopf_model(base_file, "", ""; pd = pd[:, cols], qd = qd[:, cols], N = length(cols),
                                    corrective_action_ratio = 1.0, backend = backend, form = Polar(), T = Float64)
    GPU && CUDA.synchronize()
    t1 = time_ns()
    result = madnlp(model; kw...)
    GPU && CUDA.synchronize()
    t2 = time_ns()
    k = length(cols)
    vm = reshape(Array(solution(result, vars.vm)), :, k); va = reshape(Array(solution(result, vars.va)), :, k)
    pg = reshape(Array(solution(result, vars.pg)), :, k); qg = reshape(Array(solution(result, vars.qg)), :, k)
    t3 = time_ns()
    return result, vm, va, pg, qg, (t1 - t0) / 1e9, (t2 - t1) / 1e9, (t3 - t2) / 1e9
end

function main()
    dir = OPT["instances"]; outdir = getopt(OPT, "out", "results"); case = OPT["case"]
    repeat_id = getint(OPT, "repeat", 0)
    manifest = load_manifest(dir)
    insts = select_instances(manifest; case, workload = "W2", limit = getint(OPT, "limit", 0))
    isempty(insts) && error("no W2 instances for $case")
    K = length(insts); chunk = getint(OPT, "chunk", K)
    cmeta = manifest["cases"][case]
    base_inst = only(select_instances(manifest; case, workload = "W1"))
    base_file = check_hash(dir, base_inst)
    pd = readdlm(joinpath(dir, cmeta["stack.Pd"]["file"])); qd = readdlm(joinpath(dir, cmeta["stack.Qd"]["file"]))
    size(pd, 1) == base_inst["nb"] || error("load table rows do not match the bus count")
    kw = solver_kwargs()
    variant = join(filter(!isempty, [PRESET == "default" ? "" : PRESET, "stack$(chunk)", @sprintf("tol%.0e", TOL)]), "-")
    tag = "$(ARM)__$(variant)__$(case)__W2__r$(repeat_id)"
    rf = open_results(outdir, tag, Dict{String,Any}(
        "arm" => ARM, "variant" => variant, "mode" => "stacked", "case" => case, "workload" => "W2",
        "repeat" => repeat_id, "precision" => "FP64", "start" => "cold", "solver_tol" => TOL, "chunk" => chunk,
        "options" => Dict(string(k) => string(v) for (k, v) in kw), "suite" => manifest["suite"]["name"],
        "env" => env_info(gpu = GPU ? CUDA.name(CUDA.device()) : "", instances_dir = dir,
                          cuda_runtime = GPU ? string(CUDA.runtime_version()) : "",
                          cuda_driver = GPU ? string(CUDA.driver_version()) : "",
                          cudss = GPU ? string(CuMadNLP.CUDSS.version()) : "")))

    # uncounted warm-up on two scenarios: compilation and GPU initialization
    tw = time_ns(); solve_stack(base_file, pd, qd, 1:min(2, K), kw); t_warmup = (time_ns() - tw) / 1e9

    t_first = time(); t_run = time_ns()
    for (b, lo) in enumerate(1:chunk:K)
        cols = lo:min(lo + chunk - 1, K)
        result, vm, va, pg, qg, t_setup, t_solve, t_extract = solve_stack(base_file, pd, qd, cols, kw)
        ok = result.status == MAD.SOLVE_SUCCEEDED
        ids = String[]
        for (j, c) in enumerate(cols)
            inst = insts[c]
            inst["meta"]["index"] == c - 1 || error("instance order does not match the load-table columns")
            rel = solution_relpath(rf, tag, inst["id"])
            write_solution(joinpath(outdir, rel), inst["id"], vm[:, j], va[:, j], pg[:, j], qg[:, j])
            push!(ids, inst["id"])
            emit(rf, Dict{String,Any}("record" => "solve", "instance" => inst["id"], "status" => string(result.status),
                                      "reported_success" => ok, "objective" => nothing, "iterations" => result.iter,
                                      "t_setup" => t_setup / length(cols), "t_solve" => nothing,
                                      "t_extract" => t_extract / length(cols), "batch_id" => b,
                                      "solution_file" => replace(rel, "\\" => "/")))
        end
        emit(rf, Dict{String,Any}("record" => "batch", "batch_id" => b, "size" => length(cols), "t_wall" => t_solve,
                                  "t_setup" => t_setup, "objective_sum" => Float64(result.objective),
                                  "t_solver_reported" => result.counters.total_time, "instances" => ids))
        @printf("%s stacked %d scenarios: %s  it %d  setup %.2fs  solve %.2fs  (%.3g scenarios/s)\n", ARM, length(cols),
                string(result.status), result.iter, t_setup, t_solve, length(cols) / t_solve)
        GC.gc(false); GPU && CUDA.reclaim()
    end
    emit(rf, Dict{String,Any}("record" => "footer", "t_run_wall" => (time_ns() - t_run) / 1e9, "t_warmup" => t_warmup,
                              "n" => K, "t_first_start_epoch" => t_first, "t_last_end_epoch" => time()))
    close(rf.io)
end

main()
