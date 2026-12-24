#include <cmath>
#include <cstdio>
#include <cstdlib>
#include "arm.h"
#include "ik.h"
#include "picker.h"

int failed = 0;
void expect(bool good, const char* what, double value) {
  std::printf("%s %s: %.3f\n", good ? "ok  " : "FAIL", what, value);
  failed += !good;
}

int main() {
  char name[] = "check", option[] = "--headless", *arguments[] = {name, option};
  Arm arm(2, arguments, "pick.xml");
  Ik ik(arm.model, "grip"), tip(arm.model);

  // Both models put the grip where the CAD does.
  const Joints pose = degrees({30, 60, -40, 50, -60, -70, 45});
  const std::array<double, 3> cad = {0.09575, 0.12098, 0.12044};
  expect(mju_dist3(ik.forward(pose).position.data(), cad.data()) < 1e-4, "arm.xml, mm off",
         mju_dist3(ik.forward(pose).position.data(), cad.data()) * 1000);
  char error[500] = "";
  mjModel* urdf = mj_loadXML(ROBOT_DIR "arm.urdf", nullptr, error, sizeof error);
  if (!urdf) return std::puts(error), 1;
  mjData* data = mj_makeData(urdf);
  std::copy(pose.begin(), pose.end(), data->qpos);
  mj_forward(urdf, data);
  const double off = mju_dist3(data->xpos + 3 * mj_name2id(urdf, mjOBJ_BODY, "grip"), cad.data());
  expect(off < 1e-4, "arm.urdf, mm off", off * 1000);
  mj_deleteData(data);
  mj_deleteModel(urdf);

  // Inverse kinematics finds its way back to random poses.
  int solved = 0;
  std::srand(1);
  for (int i = 0; i < 1000; i++) {
    Joints q;
    for (size_t j = 0; j < q.size(); j++) q[j] = kLowest[j] + (kHighest[j] - kLowest[j]) * (0.1 + 0.8 * std::rand() / RAND_MAX);
    const Pose goal = tip.forward(q);
    Joints guess = kHome;
    solved += tip.solve(goal, guess);
  }
  expect(solved > 900, "inverse kinematics, solved of 1000", solved);

  // The arm holds a pose against gravity.
  arm.move(degrees({0, 45, -30, 0, -20, 0, 20}), 1);
  arm.hold(0.5);
  double sag = 0;
  for (int j = 0; j < 7; j++) sag = std::max(sag, std::abs(arm.data->qpos[j] - arm.q[j]) / kDeg);
  expect(sag < 1.5, "sag, degrees", sag);

  // The learned grasp still works.
  Picker picker(arm);
  std::mt19937 random(1);
  int lifted = 0;
  for (int i = 0; i < 20; i++) {
    const auto [x, y] = Picker::spot(random);
    arm.move(Picker::kReady, 0.5);
    arm.place("block", x, y, i);
    picker.pick(x, y, i);
    lifted += arm.body("block")[2] > 0.03;
  }
  expect(lifted >= 18, "learned grasp, lifted of 20", lifted);
  return failed;
}
