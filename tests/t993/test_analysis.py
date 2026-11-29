import unittest
from analyze import category
class Attribution(unittest.TestCase):
 def test_real_runtime_under_observer_wrapper(self):
  self.assertEqual(category(['__pthread_cond_broadcast','hle_dispatch_body','__wrap_hle_dispatch_frame']),'synchronization_confirmed')
 def test_observer_gettid_is_not_runtime(self):
  self.assertEqual(category(['syscall','__wrap_me1_diag_block','_recomp_indirect_call']),'observer_confirmed')
 def test_unknown_dispatch_is_not_polling(self):
  self.assertEqual(category(['_recomp_indirect_call','recomp_lookup_guest']),'dispatch_unresolved_useful_vs_polling')
 def test_confirmed_spin(self):
  self.assertEqual(category(['__sched_yield','lift_spin_yield_c']),'polling_helper_confirmed')
 def test_kernel_without_userspace_chain(self):
  self.assertEqual(category(['*[kernel.kallsyms][+123]']),'other_unresolved')
if __name__=='__main__':unittest.main()
