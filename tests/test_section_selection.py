"""Known synthetic cross-sections: no private survey data."""
import unittest
import numpy as np
from SpeleoMapGenerator.smg_section_selection import select_section
from SpeleoMapGenerator.smg_metric_geometry import project_on_polyline, point_and_dir_at

def ring(cx=0., cz=0., width=1., height=1.):
    a=np.linspace(0,2*np.pi,320,endpoint=False)
    return np.c_[cx+width*np.cos(a),cz+height*np.sin(a)]

class SelectionTests(unittest.TestCase):
    def combined(self, *parts):
        a=np.concatenate(parts)
        return a, *select_section(a[:,0],a[:,1])

    def test_single_continuous_passage_unchanged(self):
        a,m,d=self.combined(ring())
        self.assertTrue(m.all())
        self.assertEqual(d["status"],"unchanged")

    def test_lateral_passage_excluded_not_largest(self):
        a,m,d=self.combined(ring(),ring(4,0,width=1.2,height=1.3).repeat(5,axis=0))
        self.assertTrue(m[:320].all())
        self.assertFalse(m[320:].any())
        self.assertEqual(d["status"],"filtered_review")
        self.assertEqual(d["used_points"],320)

    def test_stacked_passages_preserved_ambiguous(self):
        a,m,d=self.combined(ring(),ring(0,4))
        self.assertTrue(m.all())
        self.assertEqual(d["status"],"ambiguous")

    def test_floor_roof_only_preserved(self):
        x=np.linspace(-1,1,100)
        a,m,d=self.combined(np.c_[x,np.zeros_like(x)],np.c_[x,np.ones_like(x)*2])
        self.assertTrue(m.all())
        self.assertEqual(d["status"],"open_bands")

    def test_missing_center_retains_everything(self):
        a,m,d=self.combined(ring(-4),ring(4))
        self.assertTrue(m.all())
        self.assertEqual(d["status"],"ambiguous")

    def test_near_fragment_retained(self):
        # Disconnected sample near the lateral edge: don't delete it merely
        # because it's smaller than the main ring.
        fragment=np.c_[np.full(30,1.25),np.linspace(-.15,.15,30)]
        a,m,d=self.combined(ring(),fragment)
        self.assertTrue(m.all())

    def test_long_range_fragment_excluded_and_counts_exact(self):
        a,m,d=self.combined(ring(),ring(3,5))
        self.assertEqual(int(m.sum()),320)
        self.assertEqual(d["raw_points"]-d["used_points"],320)
        np.testing.assert_array_equal(a[m],a[:320])

    def test_vertex_and_adjacent_branch(self):
        # A tight U bend: the transverse plane crosses both legs, and the
        # original broad chainage gate admits both of them.
        V=np.array([[0,0],[1,0],[2,0],[3,0],[3,1.3],[2,1.3],[1,1.3],[0,1.3]],float)
        s0=2.8
        p,d=point_and_dir_at(V,s0)
        nrm=np.array([-d[1],d[0]])
        target=ring(width=.15)
        other=ring(1.3/nrm[1], width=.15)
        a=np.concatenate((target,other))
        xy=p + a[:,0,None]*nrm
        s,_,_=project_on_polyline(V,xy[:,0],xy[:,1])
        gate=(np.abs((xy-p)@d)<=.18)&(np.abs(s-s0)<=3)
        self.assertTrue(gate.all())
        m,info=select_section(a[gate,0],a[gate,1])
        self.assertEqual(info["status"],"filtered_review")
        self.assertTrue(m[:320].all()); self.assertFalse(m[320:].any())

    def test_extreme_extent_fails_open(self):
        a,m,d=self.combined(ring(),ring(10001))
        self.assertTrue(m.all())
        self.assertEqual(d["status"],"ambiguous")

    def test_permutation_and_vertical_shift(self):
        a,m,d=self.combined(ring(),ring(4))
        order=np.random.default_rng(42).permutation(len(a))
        m2,d2=select_section(a[order,0],a[order,1]+1234)
        np.testing.assert_array_equal(m[order],m2)
        self.assertEqual(d,d2)
