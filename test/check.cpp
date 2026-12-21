#include <cstdio>
#include "pick.h"
#include "sim.h"

int failed = 0;
void near(const char* what, const mjtNum* p, double x, double y, double z, double tolerance) {
  const double e = std::hypot(p[0] * 1000 - x, p[1] * 1000 - y, p[2] * 1000 - z);
  std::printf("%s %s: %.2f mm off\n", e < tolerance ? "ok  " : "FAIL", what, e);
  failed += e >= tolerance;
}

int main() {
  Sim sim;

  // Both models put the grip where the CAD does.
  const double pose[7] = {30, 60, -40, 50, -60, -70, 45};
  char error[500] = "";
  mjModel* urdf = mj_loadXML(ROBOT_DIR "arm.urdf", nullptr, error, sizeof error);
  if (!urdf) { std::puts(error); return 1; }
  mjData* u = mj_makeData(urdf);
  for (int j = 0; j < 7; j++) sim.d->qpos[j] = u->qpos[j] = pose[j] * mjPI / 180;
  mj_forward(sim.m, sim.d);
  mj_forward(urdf, u);
  near("arm.xml grip", sim.d->site_xpos + 3 * mj_name2id(sim.m, mjOBJ_SITE, "grip"), 95.75, 120.98, 120.44, 0.1);
  near("arm.urdf grip", u->xpos + 3 * mj_name2id(urdf, mjOBJ_BODY, "grip"), 95.75, 120.98, 120.44, 0.1);
  mj_deleteData(u);
  mj_deleteModel(urdf);

  mj_resetDataKeyframe(sim.m, sim.d, 0);
  pick(sim);
  near("block", sim.d->xpos + 3 * mj_name2id(sim.m, mjOBJ_BODY, "block"), 55, -97, 12, 8);
  return failed;
}
