// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Classroom demo: commit -> reveal -> settle, without tokens or stakes.
/// @dev Unrevealed commitments are excluded from scoring; participants must reveal.
contract BeautyContestCommitReveal {
    uint256 public roundCount;
    uint256 public constant MAX_PLAYERS = 30;

    struct Round {
        uint256 commitEnd;
        uint256 revealEnd;
        uint256 total;
        uint256 revealedCount;
        uint256 targetNumerator; // target = 2 * total / (3 * revealedCount)
        bool settled;
    }

    mapping(uint256 => Round) private rounds;
    mapping(uint256 => mapping(address => bytes32)) public commitments;
    mapping(uint256 => mapping(address => bool)) public revealed;
    mapping(uint256 => mapping(address => uint8)) public guesses;
    mapping(uint256 => address[]) private revealedPlayers;
    mapping(uint256 => address[]) private winners;
    mapping(uint256 => uint256) private commitmentCounts;

    event RoundCreated(uint256 indexed id, uint256 commitEnd, uint256 revealEnd);
    event Committed(uint256 indexed id, address indexed player);
    event Revealed(uint256 indexed id, address indexed player, uint8 guess);
    event Settled(uint256 indexed id, uint256 targetNumerator, uint256 playerCount);

    function createRound(uint256 commitBlocks, uint256 revealBlocks) external returns (uint256 id) {
        require(commitBlocks >= 2 && commitBlocks <= 1000, 'Invalid commit duration');
        require(revealBlocks >= 2 && revealBlocks <= 1000, 'Invalid reveal duration');
        id = ++roundCount;
        Round storage r = rounds[id];
        r.commitEnd = block.number + commitBlocks;
        r.revealEnd = r.commitEnd + revealBlocks;
        emit RoundCreated(id, r.commitEnd, r.revealEnd);
    }

    function commitmentFor(uint256 id, address player, uint8 guess, bytes32 salt)
        public pure returns (bytes32)
    {
        return keccak256(abi.encode(id, player, guess, salt));
    }

    function commit(uint256 id, bytes32 commitment) external {
        Round storage r = rounds[id];
        require(id > 0 && id <= roundCount, 'Unknown round');
        require(block.number <= r.commitEnd, 'Commit phase ended');
        require(commitment != bytes32(0) && commitments[id][msg.sender] == bytes32(0), 'Duplicate/empty commit');
        require(commitmentCounts[id] < MAX_PLAYERS, 'Round full');
        commitments[id][msg.sender] = commitment;
        commitmentCounts[id]++;
        emit Committed(id, msg.sender);
    }

    function reveal(uint256 id, uint8 guess, bytes32 salt) external {
        require(id > 0 && id <= roundCount, 'Unknown round');
        Round storage r = rounds[id];
        require(block.number > r.commitEnd && block.number <= r.revealEnd, 'Not reveal phase');
        require(guess <= 100, 'Guess > 100');
        require(!revealed[id][msg.sender], 'Already revealed');
        require(commitments[id][msg.sender] != bytes32(0), 'Not committed');
        require(commitments[id][msg.sender] == commitmentFor(id, msg.sender, guess, salt), 'Bad guess or salt');
        revealed[id][msg.sender] = true;
        guesses[id][msg.sender] = guess;
        revealedPlayers[id].push(msg.sender);
        r.total += guess;
        r.revealedCount++;
        emit Revealed(id, msg.sender, guess);
    }

    function settle(uint256 id) external {
        require(id > 0 && id <= roundCount, 'Unknown round');
        Round storage r = rounds[id];
        require(block.number > r.revealEnd, 'Reveal phase not finished');
        require(!r.settled && r.revealedCount != 0, 'Already settled or no reveals');
        r.settled = true;
        r.targetNumerator = 2 * r.total;
        uint256 denominator = 3 * r.revealedCount;
        uint256 best = type(uint256).max;
        for (uint256 i = 0; i < revealedPlayers[id].length; i++) {
            address player = revealedPlayers[id][i];
            uint256 scaledGuess = uint256(guesses[id][player]) * denominator;
            uint256 gap = scaledGuess > r.targetNumerator
                ? scaledGuess - r.targetNumerator : r.targetNumerator - scaledGuess;
            if (gap < best) {
                delete winners[id];
                best = gap;
                winners[id].push(player);
            } else if (gap == best) {
                winners[id].push(player);
            }
        }
        emit Settled(id, r.targetNumerator, r.revealedCount);
    }

    function getRound(uint256 id) external view returns (
        uint256 commitEnd, uint256 revealEnd, uint256 total, uint256 revealedCount, bool settled
    ) {
        require(id > 0 && id <= roundCount, 'Unknown round');
        Round storage r = rounds[id];
        return (r.commitEnd, r.revealEnd, r.total, r.revealedCount, r.settled);
    }

    function getPlayers(uint256 id) external view returns (address[] memory) { return revealedPlayers[id]; }
    function getWinners(uint256 id) external view returns (address[] memory) { return winners[id]; }
    function getCommitmentCount(uint256 id) external view returns (uint256) { return commitmentCounts[id]; }
}
