function runBodyExamples(examplesFile, outputFile, side)
% runBodyExamples - Run the examples of a pull request description
%
%   runBodyExamples(examplesFile, outputFile, side) runs the example code
%   blocks listed in the JSON file examplesFile, written by
%   extract-pr-examples/extract_examples.py, and writes the text each
%   block printed to the JSON file outputFile. side is "before" (the base
%   branch) or "after" (the pull request): a block runs when its role is
%   "setup", "both" or the given side.
%
%   Blocks with the same scope share a workspace, in the order they appear,
%   so a setup block's variables are visible to the blocks after it. Each
%   scope starts with an empty workspace.
%
%   A block that throws does not stop the run. Its output is what it
%   printed before the error, followed by the line "Error: <message>".

    arguments
        examplesFile (1,1) string
        outputFile (1,1) string
        side (1,1) string {mustBeMember(side, ["before", "after"])}
    end

    data = jsondecode(fileread(examplesFile));
    examples = data.examples;
    if iscell(examples)
        examples = [examples{:}];
    end

    records = {};
    if ~isempty(examples)
        roles = string({examples.role});
        examples = examples(ismember(roles, ["setup", "both", side]));
    end
    if ~isempty(examples)
        scopes = [examples.scope];
        for scope = unique(scopes, 'stable')
            scopeExamples = examples(scopes == scope);
            fprintf('\n=== Examples under "%s" (%s) ===\n', scopeExamples(1).heading, side);
            outputs = runScope({scopeExamples.code}); % local function
            for i = 1:numel(scopeExamples)
                fprintf('\n--- %s ---\n%s\n', scopeExamples(i).id, outputs{i});
                records{end+1} = struct( ...
                    'id', scopeExamples(i).id, ...
                    'output', outputs{i}); %#ok<AGROW>
            end
            try
                close('all', 'force')
            catch
            end
        end
    end

    fileId = fopen(outputFile, 'w', 'n', 'UTF-8');
    assert(fileId ~= -1, 'MatBoxActions:BeforeAfter:CannotWrite', ...
        'Could not open %s for writing', outputFile);
    closer = onCleanup(@() fclose(fileId));
    fprintf(fileId, '%s', jsonencode(struct('side', char(side), 'examples', {records})));
end

function outputs = runScope(codes)
% Run code blocks one after the other in this function's workspace.
%
% The state of the loop is kept in application data, not in variables, so
% that a block which calls "clear" does not stop the run, and so that the
% blocks see as few of the runner's variables as possible.

    setappdata(0, 'MatBoxActionsExamples', ...
        struct('codes', {codes}, 'outputs', {cell(size(codes))}, 'index', 1));
    clear codes

    while hasNextBlock() % local function
        try
            matboxActionsOutput__ = evalc(nextBlockCode()); % local function
        catch matboxActionsException__
            % The block could not be parsed
            matboxActionsOutput__ = '';
            setappdata(0, 'MatBoxActionsExampleError', matboxActionsException__);
        end
        storeBlockOutput(matboxActionsOutput__); % local function
        clear matboxActionsOutput__ matboxActionsException__
    end

    outputs = getappdata(0, 'MatBoxActionsExamples').outputs;
    rmappdata(0, 'MatBoxActionsExamples');
end

function tf = hasNextBlock()
    state = getappdata(0, 'MatBoxActionsExamples');
    tf = state.index <= numel(state.codes);
end

function code = nextBlockCode()
% Wrap the block so that an error keeps the output printed before it
    state = getappdata(0, 'MatBoxActionsExamples');
    if isappdata(0, 'MatBoxActionsExampleError')
        rmappdata(0, 'MatBoxActionsExampleError');
    end
    code = sprintf([ ...
        'try\n%s\ncatch matboxActionsException__\n', ...
        'setappdata(0, ''MatBoxActionsExampleError'', matboxActionsException__);\n', ...
        'clear matboxActionsException__\nend'], state.codes{state.index});
end

function storeBlockOutput(output)
    state = getappdata(0, 'MatBoxActionsExamples');
    output = char(output);
    if isappdata(0, 'MatBoxActionsExampleError')
        exception = getappdata(0, 'MatBoxActionsExampleError');
        rmappdata(0, 'MatBoxActionsExampleError');
        if ~isempty(output) && output(end) ~= newline
            output = [output, newline];
        end
        output = [output, 'Error: ', char(exception.message)];
    end
    state.outputs{state.index} = output;
    state.index = state.index + 1;
    setappdata(0, 'MatBoxActionsExamples', state);
end
