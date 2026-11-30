const fs = require('fs');
const path = require('path');
const hre = require('hardhat');

async function main() {
  const chainId = Number((await hre.ethers.provider.getNetwork()).chainId);
  if (![31337, 11155111].includes(chainId)) {
    throw new Error('FinMind supports Hardhat Local and Sepolia only');
  }
  const [deployer] = await hre.ethers.getSigners();
  if (!deployer) {
    throw new Error('Set DEMO_TESTNET_PRIVATE_KEY before deploying');
  }
  const filename = path.join(__dirname, '../../blockchain',
    chainId === 11155111 ? 'sepolia_deployment.json' : 'local_deployment.json');
  let output = {
    chain_id: chainId,
    network: chainId === 11155111 ? 'sepolia' : 'localhost',
    deployer: deployer.address,
    contracts: {
      registry_abi: hre.artifacts.readArtifactSync('FinMindRegistry').abi,
      game_abi: hre.artifacts.readArtifactSync('BeautyContestCommitReveal').abi,
    },
  };
  // Resume a partial Sepolia deployment to avoid paying twice for the first contract.
  if (chainId === 11155111 && fs.existsSync(filename)) {
    const previous = JSON.parse(fs.readFileSync(filename, 'utf8'));
    if (previous.chain_id !== chainId) {
      throw new Error('Deployment file belongs to another network');
    }
    output = { ...output, ...previous };
  }

  function save() {
    fs.mkdirSync(path.dirname(filename), { recursive: true });
    fs.writeFileSync(filename + '.tmp', JSON.stringify(output, null, 2));
    fs.renameSync(filename + '.tmp', filename);
  }

  async function deploy(name, field) {
    const existing = output[field];
    if (existing && await hre.ethers.provider.getCode(existing) !== '0x') {
      console.log(name + ': ' + existing + ' (already deployed)');
      return;
    }
    const pendingHash = output[field + '_transaction'];
    if (pendingHash) {
      const receipt = await hre.ethers.provider.waitForTransaction(pendingHash, 1, 180000);
      if (!receipt) {
        throw new Error('Deployment still pending. Check transaction ' + pendingHash);
      }
      if (receipt.status === 1) {
        output[field] = receipt.contractAddress;
        save();
        console.log(name + ': ' + receipt.contractAddress);
        return;
      }
    }
    const contract = await hre.ethers.deployContract(name);
    const transaction = contract.deploymentTransaction();
    output[field + '_transaction'] = transaction.hash;
    save();
    console.log(name + ' submitted: ' + transaction.hash);
    const receipt = await transaction.wait(1, 180000);
    if (!receipt || receipt.status !== 1) {
      throw new Error('Deployment not confirmed. Check transaction ' + transaction.hash);
    }
    output[field] = await contract.getAddress();
    save();
    console.log(name + ': ' + output[field]);
  }

  console.log('Network chain ID:', chainId);
  console.log('Deployer:', deployer.address);
  await deploy('FinMindRegistry', 'registry');
  await deploy('BeautyContestCommitReveal', 'beauty_game');
  console.log('Deployment saved to blockchain/' + path.basename(filename));
}

main().catch(error => {
  console.error(error.shortMessage || error.reason || error.message);
  process.exitCode = 1;
});
