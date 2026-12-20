# Create the two Julia environments the runners use, at pinned versions.
#
#   julia julia/setup.jl            # ExaModels / MadNLP / Ipopt environment in julia/env
#   julia julia/setup.jl --pm       # also the PowerModels reference environment in julia/env_pm
#   julia julia/setup.jl --no-gpu   # leave CUDA and CuMadNLP out (CPU arms only)
#
# Versions are the ones registered on 15 December 2026, which the runners were written
# against. The resolved Manifest.toml files are part of the benchmark record: keep them.

import Pkg

here = @__DIR__
gpu = !("--no-gpu" in ARGS)

Pkg.activate(joinpath(here, "env"))
specs = [
    Pkg.PackageSpec(name = "ExaModels", version = "0.15.0"),
    Pkg.PackageSpec(name = "ExaModelsPower", version = "0.4.8"),
    Pkg.PackageSpec(name = "MadNLP", version = "0.12.1"),
    Pkg.PackageSpec(name = "NLPModelsIpopt"),
    Pkg.PackageSpec(name = "JSON"),
]
gpu && append!(specs, [Pkg.PackageSpec(name = "CuMadNLP", version = "0.12.1"), Pkg.PackageSpec(name = "CUDA")])
Pkg.add(specs)
Pkg.precompile()
Pkg.status()

if "--pm" in ARGS
    Pkg.activate(joinpath(here, "env_pm"))
    Pkg.add([Pkg.PackageSpec(name = "PowerModels"), Pkg.PackageSpec(name = "Ipopt"),
             Pkg.PackageSpec(name = "JuMP"), Pkg.PackageSpec(name = "JSON")])
    Pkg.precompile()
    Pkg.status()
end

println("\nDone. If you hold an HSL licence, add HSL_jll to julia/env as the MadNLP installation page describes;")
println("the CPU arms then accept --linear-solver ma27.")
