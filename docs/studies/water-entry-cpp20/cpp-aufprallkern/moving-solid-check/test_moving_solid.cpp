#include "moving_solid.hpp"

#include <algorithm>
#include <array>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {
using namespace cp2::moving;

constexpr Grid grid{{-1.25,-1.0,-1.0},0.25,10,8,8};
constexpr Sphere rock{{-0.26,0.07,-0.11},0.48};
constexpr double rho = 998.0;
constexpr Vec carrier{0.25,-0.07,0.4}; // a fixed manufactured momentum carrier
constexpr double pi = std::numbers::pi_v<double>;
constexpr double tol = 2e-14;
constexpr double exact_total = (4.0/3.0)*pi*rock.radius*rock.radius*rock.radius;

void require(bool ok, std::string_view message) {
    if (!ok) throw std::runtime_error(std::string(message));
}

void near(double value, double expected, double limit, std::string_view message) {
    if (!(std::abs(value-expected) <= limit)) {
        std::cerr << message << " actual=" << value << " expected=" << expected
                  << " tolerance=" << limit << '\n';
        throw std::runtime_error(std::string(message));
    }
}

template<class Fn>
void rejected(Fn trial, std::string_view why) {
    try {
        trial();
    } catch (const std::invalid_argument& e) {
        if (std::string_view(e.what()).find(why) != std::string_view::npos) return;
        throw;
    }
    throw std::runtime_error("negative control not rejected: " + std::string(why));
}

// Independent analytic volume oracle: complete transverse sphere section
// pi(R^2-z^2) integrated between signed planes normal to x.
double spherical_slab(double l, double u, double cx, double r) {
    l=std::clamp(l-cx,-r,r);
    u=std::clamp(u-cx,-r,r);
    const auto primitive = [r](double x) { return pi*(r*r*x-x*x*x/3.0); };
    return primitive(u)-primitive(l);
}

struct GeometryErrors { double whole{}, cell_slabs{}, face_slabs{}; };

GeometryErrors check_slab_oracle(const Ledger& q, double shift) {
    GeometryErrors err;
    double tot_old=0, tot_new=0;
    const auto v = grid.cell_volume();
    near(spherical_slab(-2,2,rock.center.x,rock.radius),exact_total,tol,"whole sphere oracle");
    for (std::size_t i=0;i<grid.nx;++i) {
        const double left = grid.lower.x + grid.h*static_cast<double>(i);
        const double right = left + grid.h;
        double old_solid=0,new_solid=0;
        for (std::size_t k=0;k<grid.nz;++k) for (std::size_t j=0;j<grid.ny;++j) {
            const auto& c = q.cells[grid.ic(i,j,k)];
            old_solid += v-c.old_fluid;
            new_solid += v-c.new_fluid;
        }
        tot_old += old_solid;
        tot_new += new_solid;
        err.cell_slabs = std::max({err.cell_slabs,
            std::abs(old_solid-spherical_slab(left,right,rock.center.x,rock.radius)),
            std::abs(new_solid-spherical_slab(left,right,rock.center.x+shift,rock.radius))});
    }
    for (std::size_t i=0;i<=grid.nx;++i) {
        const double x=grid.lower.x + grid.h*static_cast<double>(i);
        double solid_swept=0;
        for (std::size_t k=0;k<grid.nz;++k) for (std::size_t j=0;j<grid.ny;++j) {
            const auto& f = q.x_faces[grid.ix(i,j,k)];
            solid_swept += f.solid;
            require(shift*f.solid >= 0,"sweep sign follows translation");
        }
        err.face_slabs = std::max(err.face_slabs,
            std::abs(solid_swept-spherical_slab(x-shift,x,rock.center.x,rock.radius)));
    }
    near(tot_old,tot_new,tol,"origin-independent total solid volume");
    err.whole=std::max(std::abs(tot_old-exact_total),std::abs(tot_new-exact_total));
    return err;
}

void positive_and_negative_translations() {
    std::cout << "shift,subdivisions,changing_cells,gaining_cells,losing_cells,changing_partial,"
                 "exposed_from_solid,covered_to_solid,max_local_V_m3,max_local_mass_kg,"
                 "max_tracer_momentum_kg_m_s,global_V_m3,"
                 "whole_sphere_error_m3,max_cell_slab_error_m3,max_face_slab_error_m3\n";
    for (const double dx : {0.62, -0.46, 0.075}) {
        for (const std::size_t n : {2u,4u,8u,16u,32u}) {
            const Ledger q = manufacture(grid,rock,dx,n,rho,carrier);
            const Report a = audit(grid,q,rho,carrier);
            const GeometryErrors err = check_slab_oracle(q,dx);
            require(a.changing>0 && a.gaining>0 && a.losing>0 &&
                a.changing_partial>0,"translation really changes fractional cells");
            if (std::abs(dx) > grid.h) {
                require(a.exposed_from_solid > 0 && a.covered_to_solid > 0,
                        "multi-cell translation exposes and covers previously pure-solid cells");
            }
            if (n == 32) {
                require(err.whole / exact_total < 3e-4,"global volume accuracy");
                require(err.cell_slabs / exact_total < 3e-4,"sectioned old/new volume accuracy");
                require(err.face_slabs / exact_total < 3e-4,"analytic swept slab accuracy");
            }
            std::cout << dx << ',' << n << ',' << a.changing << ',' << a.gaining << ','
                      << a.losing << ',' << a.changing_partial << ',' << a.exposed_from_solid << ','
                      << a.covered_to_solid << ','
                      << a.max_local_volume_residual << ',' << a.max_local_mass_residual << ','
                      << a.max_local_momentum_residual << ',' << a.total_volume_change << ','
                      << err.whole << ',' << err.cell_slabs << ',' << err.face_slabs << '\n';
        }
    }
}

void check_ownership() {
    const auto stationary = manufacture(grid,rock,0,8,rho,carrier);
    const auto a = audit(grid,stationary,rho,carrier);
    require(a.changing == 0,"stationary geometry unchanged");
    require(a.max_local_volume_residual == 0,"stationary GCL exactly zero");
    for (const auto& f : stationary.x_faces) require(f.solid==0 && f.fluid==0,"zero stationary flux");
    for (const auto& c : stationary.cells) require(c.old_fluid==c.new_fluid,"exact stationary equality");
    const auto one = manufacture(grid,rock,grid.h,8,rho,carrier);
    (void)audit(grid,one,rho,carrier);
    for (std::size_t k=0;k<grid.nz;++k) for (std::size_t j=0;j<grid.ny;++j) {
        for (std::size_t i=0;i<grid.nx;++i) {
            const auto id=grid.ic(i,j,k);
            const double moved = i==0 ? grid.cell_volume() : one.cells[grid.ic(i-1,j,k)].old_fluid;
            near(one.cells[id].new_fluid,moved,tol,"one-cell ownership permutation");
        }
    }
    for (const double sign : {1.0,-1.0}) {
        const double a_shift = sign*0.17, b_shift = sign*0.23;
        const Sphere mid{rock.center+Vec{a_shift,0,0},rock.radius};
        const auto first=manufacture(grid,rock,a_shift,8,rho,carrier);
        const auto second=manufacture(grid,mid,b_shift,8,rho,carrier);
        const auto both=manufacture(grid,rock,a_shift+b_shift,8,rho,carrier);
        (void)audit(grid,first,rho,carrier);
        (void)audit(grid,second,rho,carrier);
        (void)audit(grid,both,rho,carrier);
        for (std::size_t i=0;i<both.cells.size();++i) {
            near(first.cells[i].new_fluid,second.cells[i].old_fluid,tol,"substep geometry handshake");
            near(second.cells[i].new_fluid,both.cells[i].new_fluid,tol,"substep endpoint");
        }
        for (std::size_t i=0;i<both.x_faces.size();++i) {
            near(first.x_faces[i].solid+second.x_faces[i].solid,
                 both.x_faces[i].solid,tol,"oriented substep sweeps compose");
        }
    }
    auto permuted=one;
    std::reverse(permuted.x_faces.begin(),permuted.x_faces.end());
    near(audit(grid,permuted,rho,carrier).max_local_volume_residual,
         audit(grid,one,rho,carrier).max_local_volume_residual,0,"face-order independence");

    constexpr Grid oct_domain{{-1,-1,-1},0.25,8,8,8};
    constexpr Sphere oct_sphere{{0,0,0},0.21};
    const auto oct = manufacture(oct_domain,oct_sphere,0,64,rho,carrier);
    (void)audit(oct_domain,oct,rho,carrier);
    constexpr double volume = (4.0/3.0)*pi*oct_sphere.radius*oct_sphere.radius*oct_sphere.radius;
    std::size_t occupied=0;
    for (const auto& c : oct.cells) {
        const double solid=oct_domain.cell_volume()-c.old_fluid;
        if (solid == 0) continue;
        near(solid,volume/8.0,1e-4*(volume/8.0),"analytic cell octant volume");
        ++occupied;
    }
    require(occupied==8,"sphere centered on grid vertex has exactly eight positive owners");
    std::cout << "stationary,one_cell_permutation,substep_composition,face_order,analytic_eight_octants PASS\n";
}

void check_faults() {
    const auto q = manufacture(grid,rock,0.62,8,rho,carrier);
    auto bad = q;
    bad.x_faces.pop_back();
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"incomplete");
    bad=q;
    bad.x_faces[0]=bad.x_faces[1];
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"duplicate");
    bad=q;
    auto& face=bad.x_faces[grid.ix(4,4,4)];
    require(std::abs(face.solid)>1e-5,"negative control starts at an active face");
    face.fluid *= -1;
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"complementary");
    bad=q;
    auto& invented=bad.x_faces[grid.ix(4,4,4)];
    invented.solid += 1e-5;
    invented.fluid -= 1e-5;
    invented.fluid_momentum=carrier*(rho*invented.fluid);
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"local geometric conservation");
    bad=q;
    auto& leak=bad.x_faces[grid.ix(0,4,4)];
    leak.solid=-1e-6;
    leak.fluid=1e-6;
    leak.fluid_momentum=carrier*(rho*leak.fluid);
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"boundary flux");
    bad=q;
    bad.x_faces[grid.ix(4,4,4)].fluid_momentum={};
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"face momentum");
    bad=q;
    bad.cells[0].new_fluid=-1e-10;
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"outside geometry bounds");

    // A globally conservative artificial correction must also be rejected.
    bad=q;
    std::array<std::size_t,2> cuts{};
    std::size_t found=0;
    for (std::size_t i=0;i<bad.cells.size() && found<2;++i) {
        const double nv=bad.cells[i].new_fluid;
        if (nv>1e-4 && nv<grid.cell_volume()-1e-4) cuts[found++]=i;
    }
    require(found==2,"two fractional cells for global cancellation fault");
    bad.cells[cuts[0]].new_fluid += 1e-5;
    bad.cells[cuts[1]].new_fluid -= 1e-5;
    rejected([&]{(void)audit(grid,bad,rho,carrier);},"local geometric conservation");
    rejected([&]{(void)manufacture(grid,rock,3.0,8,rho,carrier);},"sphere leaves");
    std::cout << "nine_fault_controls PASS\n";
}
} // namespace

int main() {
    try {
        std::cout << std::scientific << std::setprecision(10);
        positive_and_negative_translations();
        check_ownership();
        check_faults();
        std::cout << "ALL moving sphere kinematic volume / flux controls PASS\n";
        return EXIT_SUCCESS;
    } catch (const std::exception& e) {
        std::cerr << "FAIL: " << e.what() << '\n';
        return EXIT_FAILURE;
    }
}
