// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Stores only experiment fingerprints and small public metadata, never raw data.
contract FinMindRegistry {
    struct Experiment {
        bytes32 digest;
        address author;
        uint64 timestamp;
        string label;
        string modelVersion;
    }

    Experiment[] private experiments;
    mapping(bytes32 => uint256) private experimentIndexPlusOne;

    event ExperimentRecorded(
        uint256 indexed experimentId,
        bytes32 indexed digest,
        address indexed author,
        string label
    );

    function recordExperiment(bytes32 digest, string calldata label, string calldata modelVersion)
        external returns (uint256 id)
    {
        require(digest != bytes32(0), 'Empty digest');
        require(experimentIndexPlusOne[digest] == 0, 'Already recorded');
        require(bytes(label).length > 0 && bytes(label).length <= 100, 'Invalid label');
        require(bytes(modelVersion).length > 0 && bytes(modelVersion).length <= 60, 'Invalid version');

        id = experiments.length;
        experiments.push(Experiment(digest, msg.sender, uint64(block.timestamp), label, modelVersion));
        experimentIndexPlusOne[digest] = id + 1;
        emit ExperimentRecorded(id, digest, msg.sender, label);
    }

    function count() external view returns (uint256) { return experiments.length; }

    function getExperiment(uint256 id) external view returns (Experiment memory) {
        require(id < experiments.length, 'Unknown experiment');
        return experiments[id];
    }

    function verify(bytes32 digest) external view returns (bool exists, uint256 id) {
        uint256 indexPlusOne = experimentIndexPlusOne[digest];
        return (indexPlusOne != 0, indexPlusOne == 0 ? 0 : indexPlusOne - 1);
    }
}
