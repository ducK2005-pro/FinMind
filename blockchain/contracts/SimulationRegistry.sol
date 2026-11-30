// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SimulationRegistry {
    mapping(bytes32 => bool) private registered;
    event ResultRegistered(bytes32 indexed digest, address indexed recorder, uint256 timestamp);

    function registerResult(bytes32 digest) external {
        require(!registered[digest], "Already registered");
        registered[digest] = true;
        emit ResultRegistered(digest, msg.sender, block.timestamp);
    }

    function exists(bytes32 digest) external view returns (bool) {
        return registered[digest];
    }
}
