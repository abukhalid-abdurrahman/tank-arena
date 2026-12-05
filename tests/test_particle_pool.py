import pytest
from pygame.math import Vector2

from effects.particle_pool import ParticlePool


def emit(pool, x=0.0, lifetime=1.0, velocity=(0, 0)):
    return pool.emit(Vector2(x, 0), Vector2(velocity), lifetime)


def test_new_pool_has_no_live_particles():
    pool = ParticlePool(capacity=4)

    assert pool.alive_count == 0 and pool.capacity == 4


def test_particles_drift_and_age():
    pool = ParticlePool(capacity=4)
    particle = emit(pool, velocity=(10, 0), lifetime=2.0)

    pool.update(0.5)

    assert particle.position == Vector2(5, 0)
    assert particle.life_fraction == pytest.approx(0.25)


def test_particles_die_at_the_end_of_their_lifetime():
    pool = ParticlePool(capacity=4)
    emit(pool, lifetime=0.5)
    emit(pool, lifetime=2.0)

    pool.update(0.5)

    assert pool.alive_count == 1


def test_dead_particles_are_reused_instead_of_allocating_new_ones():
    pool = ParticlePool(capacity=2)
    first = emit(pool, lifetime=0.1)
    pool.update(0.2)

    reused = [emit(pool), emit(pool)]

    assert any(particle is first for particle in reused)
    assert pool.capacity == 2


def test_full_pool_recycles_the_oldest_particle():
    pool = ParticlePool(capacity=3)
    oldest = emit(pool, x=1)
    emit(pool, x=2)
    emit(pool, x=3)

    newest = emit(pool, x=4)

    assert newest is oldest
    assert sorted(particle.position.x for particle in pool.alive_particles()) == [2, 3, 4]


def test_clear_kills_every_particle():
    pool = ParticlePool(capacity=3)
    emit(pool)
    emit(pool)

    pool.clear()

    assert pool.alive_count == 0
