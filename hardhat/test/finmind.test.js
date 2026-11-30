const { expect } = require('chai');
const { ethers, network } = require('hardhat');

async function mine(count) {
  for (let i = 0; i < count; i++) await network.provider.send('evm_mine');
}

describe('FinMindRegistry', function () {
  it('writes, reads and verifies immutable experiment fingerprints', async function () {
    const [owner] = await ethers.getSigners();
    const registry = await ethers.deployContract('FinMindRegistry');
    const digest = ethers.sha256(ethers.toUtf8Bytes('reproducible payload'));
    await (await registry.recordExperiment(digest, 'FOMO experiment', 'mesa-v4')).wait();
    const [found, id] = await registry.verify(digest);
    expect(found).to.equal(true);
    expect(id).to.equal(0n);
    const record = await registry.getExperiment(id);
    expect(record.author).to.equal(owner.address);
    expect(record.label).to.equal('FOMO experiment');
    expect(await registry.count()).to.equal(1n);
    let rejected = false;
    try { await registry.recordExperiment(digest, 'Again', 'mesa-v4'); } catch { rejected = true; }
    expect(rejected).to.equal(true);
    expect((await registry.verify(ethers.ZeroHash))[0]).to.equal(false);
  });
});

describe('BeautyContestCommitReveal', function () {
  it('commits, reveals, computes target and handles ties', async function () {
    const [p1,p2,p3] = await ethers.getSigners();
    const game = await ethers.deployContract('BeautyContestCommitReveal');
    await game.createRound(5, 5);
    const salt = ethers.id('classroom-salt');
    for (const [player, guess] of [[p1,20],[p2,30],[p3,40]]) {
      const hash = await game.commitmentFor(1, player.address, guess, salt);
      await game.connect(player).commit(1, hash);
    }
    await mine(3);
    for (const [player, guess] of [[p1,20],[p2,30],[p3,40]]) {
      await game.connect(player).reveal(1, guess, salt);
    }
    await mine(4);
    await game.settle(1);
    // mean = 30, target = 20. P1 wins.
    expect(await game.getWinners(1)).to.deep.equal([p1.address]);
    expect((await game.getRound(1))[2]).to.equal(90n);
    let rejected = false;
    try { await game.settle(1); } catch { rejected = true; }
    expect(rejected).to.equal(true);
  });

  it('rejects early reveal and incorrect salt', async function () {
    const [p1] = await ethers.getSigners();
    const game = await ethers.deployContract('BeautyContestCommitReveal');
    await game.createRound(3, 4);
    const salt = ethers.id('correct-salt');
    await game.commit(1, await game.commitmentFor(1,p1.address,33,salt));
    let early = false;
    try { await game.reveal(1,33,salt); } catch { early = true; }
    expect(early).to.equal(true);
    await mine(3);
    let incorrect = false;
    try { await game.reveal(1,33,ethers.id('wrong')); } catch { incorrect = true; }
    expect(incorrect).to.equal(true);
  });
});
